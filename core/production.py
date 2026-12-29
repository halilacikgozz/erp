"""Vardiya, rezervasyon tüketimi, ürün onayı ve sevk hareketleri."""
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .capacity import SlotForm
from .models import CapacitySlot
from .models import MaterialAllocation, MaterialLot, MaterialUse, Order, ProductionCorrection, Shift, ShiftEvent, WorkOrder


class ShiftForm(forms.ModelForm):
    token = forms.UUIDField(widget=forms.HiddenInput, initial=uuid4)
    minutes = forms.IntegerField(label="Çalışma süresi (dk)", min_value=1, max_value=1440)
    quantity = forms.IntegerField(label="Üretilen adet", min_value=1, max_value=1000000)

    class Meta:
        model = Shift
        fields = ["day", "period", "worker", "minutes", "quantity"]
        widgets = {"day": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}

    def clean_day(self):
        day = self.cleaned_data["day"]
        if day > timezone.localdate():
            raise forms.ValidationError("Gelecek tarihli üretim kaydedilemez.")
        return day

    def __init__(self, job, data=None):
        super().__init__(data, initial={"day": timezone.localdate(), "worker": job.responsible})
        self.fields["quantity"].widget.attrs["max"] = job.to_make
        self.requirements = list(job.order.requirements.filter(
            material__company_id=job.order.company_id).select_related("material").prefetch_related("allocations__release").order_by("pk"))
        self.losses = []
        for req in self.requirements:
            key = str(req.pk)
            self.fields["scrap_" + key] = forms.DecimalField(
                label=f"Fire ({req.material.get_unit_display()})", required=False, min_value=Decimal(0),
                max_digits=16, decimal_places=3)
            self.fields["lot_" + key] = forms.ModelChoiceField(
                label="Serbest stok lotu", required=False,
                queryset=req.material.lots.filter(available__gt=0).select_related("material").order_by("pk"))
            self.fields["reason_" + key] = forms.CharField(label="Fire nedeni", max_length=250, required=False)
            self.losses.append((req, self["scrap_" + key], self["lot_" + key], self["reason_" + key]))

    def clean(self):
        data = super().clean()
        for req in self.requirements:
            key = str(req.pk)
            if data.get("scrap_" + key):
                for prefix in ("lot_", "reason_"):
                    if not data.get(prefix + key):
                        self.add_error(prefix + key, "Fire için bu alan gereklidir.")
        return data


class Decision(forms.Form):
    quantity = forms.IntegerField(min_value=1, max_value=1000000)
    reference = forms.CharField(max_length=100)
    token = forms.UUIDField()


def detail_context(request, job, form=None):
    shifts = list(job.shifts.select_related("actor").prefetch_related(
        "uses__lot__material", "events__actor", "events__productioncorrection_set").order_by("-day", "-pk"))
    for shift in shifts:
        shift.rejection_token = uuid4()
        shift.approval_token = uuid4()
        shift.shipping_token = uuid4()
        for event in shift.events.all():
            if event.kind == "ship":
                event.reverse_token = uuid4()
    if (not job.cancelled_at and job.to_make and request.operator and "stock" in request.modules
            and (job.order.started or not job.order.product.requires_slot or job.slots.filter(cancelled_at=None).exists())):
        form = form if form is not None else ShiftForm(job)
    context = dict(title=job.number, job=job, shifts=shifts, shift_form=form, corrections=job.corrections.select_related("actor").order_by("-pk"))
    if "planning" in request.modules:
        context.update(slot=job.slots.filter(cancelled_at=None).first(), slot_form=SlotForm())
    return context


def locked_job(cid, jid):
    job = get_object_or_404(WorkOrder, pk=jid, order__company_id=cid, order__product__company_id=cid)
    order = get_object_or_404(Order.objects.select_for_update(), pk=job.order_id, company_id=cid, stage="planning")
    job.refresh_from_db()
    job.order = order
    if job.cancelled_at or job.target != order.quantity:
        raise ValueError("İş emri kapalı veya sipariş miktarı değişmiş.")
    return job


def consume(shift, form):
    order = shift.job.order
    if not form.requirements or len(form.requirements) != order.requirements.filter(
            material__company_id=order.company_id).count():
        raise ValueError("İş emrinin malzeme ihtiyaçlarını kontrol edin.")
    gross = shift.job.shifts.aggregate(total=Sum("quantity"))["total"]
    for req in form.requirements:
        # Cumulative rounding prevents small shifts from accumulating rounding differences.
        through = req.quantity * gross / order.quantity
        if req.material.whole_units:
            from decimal import ROUND_CEILING
            through = through.to_integral_value(rounding=ROUND_CEILING)
        else:
            through = through.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        allocations = list(MaterialAllocation.objects.select_for_update(of=("self",)).filter(
            requirement=req, release__isnull=True, lot__material=req.material).order_by("created", "pk"))
        if sum(a.quantity for a in allocations if not a.replacement) != req.quantity:
            raise ValueError(f"{req.material.code} için rezervasyon eksik veya tutarsız.")
        need = through - sum(a.consumed for a in allocations)
        if need < 0:
            raise ValueError("Tüketim bakiyesi uyuşmuyor.")
        for allocation in allocations:
            take = min(need, allocation.remaining)
            if take and req.material.lab_required and not allocation.lot.has_quality_source:
                raise ValueError(f"{req.material.code} için onaylı kaynak gerekli.")
            if take:
                allocation.consumed += take
                allocation.save(update_fields=["consumed"])
                MaterialUse.objects.create(shift=shift, requirement=req, lot_id=allocation.lot_id,
                                           allocation=allocation, quantity=take)
                need -= take
        if need and gross > order.quantity:
            for lot in MaterialLot.objects.select_for_update().filter(
                    material=req.material, available__gt=0).order_by("pk"):
                if not need:
                    break
                if req.material.lab_required and not lot.has_quality_source:
                    continue
                take = min(need, lot.available)
                lot.available -= take
                lot.save(update_fields=["available"])
                extra = MaterialAllocation.objects.create(requirement=req, lot=lot, quantity=take,
                                                          consumed=take, replacement=True)
                MaterialUse.objects.create(shift=shift, requirement=req, lot=lot,
                                           allocation=extra, quantity=take)
                need -= take
        if need:
            raise ValueError(f"{req.material.code} için {need} {req.material.unit} ek serbest stok gerekiyor.")
        key = str(req.pk)
        scrap = form.cleaned_data["scrap_" + key]
        if scrap:
            lot = MaterialLot.objects.select_for_update().get(
                pk=form.cleaned_data["lot_" + key].pk, material=req.material)
            if req.material.lab_required and not lot.has_quality_source:
                raise ValueError("Fire için onaylı kaynak lotu seçin.")
            if scrap > lot.available:
                raise ValueError(f"{req.material.code} için serbest stok fireyi karşılamıyor.")
            lot.available -= scrap
            lot.save(update_fields=["available"])
            MaterialUse.objects.create(shift=shift, requirement=req, lot=lot, quantity=scrap,
                                       scrap=True, reason=form.cleaned_data["reason_" + key])


@require_POST
def record(request, cid, jid):
    if not request.operator:
        raise PermissionDenied
    form = None
    try:
        with transaction.atomic():
            job = locked_job(cid, jid)
            if job.order.product.requires_slot and not job.order.started and not job.slots.filter(cancelled_at=None).exists():
                raise ValueError("Üretimden önce iş emrine kapasite zamanı ayırın.")
            form = ShiftForm(job, request.POST)
            if not form.is_valid():
                return render(request, "work_order.html", detail_context(request, job, form))
            if Shift.objects.filter(token=form.cleaned_data["token"]).exists():
                raise ValueError("Bu vardiya bildirimi daha önce kaydedildi.")
            if form.cleaned_data["quantity"] > job.to_make:
                raise ValueError("Bildirim kalan üretim hedefini aşıyor.")
            shift = form.save(commit=False)
            shift.job = job
            shift.actor = request.user
            shift.token = form.cleaned_data["token"]
            shift.save()
            consume(shift, form)
            job.order.produced += shift.quantity
            job.order.started = True
            job.order.save(update_fields=["produced", "started"])
    except IntegrityError:
        messages.error(request, "Kayıt çakışması oluştu. Son hareketleri kontrol edin.")
    except ValueError as exc:
        request.audit_rejected = True
        if form is not None and job.to_make:
            form.add_error(None, str(exc))
            return render(request, "work_order.html", detail_context(request, job, form))
        messages.error(request, str(exc))
    else:
        request.audit_target = shift
        request.audit_completed = True
        request.audit_details = {"day": shift.day.isoformat(), "period": shift.period,
                                 "worker": shift.worker, "minutes": shift.minutes,
                                 "quantity": shift.quantity}
        messages.success(request, "Vardiya ve malzeme hareketleri kaydedildi.")
    return redirect("work_order", cid=cid, jid=jid)


@require_POST
def decide(request, cid, jid, sid, kind):
    if kind == "approve" and not request.final_inspector:
        raise PermissionDenied
    if kind == "ship" and not request.dispatcher:
        raise PermissionDenied
    try:
        with transaction.atomic():
            job = locked_job(cid, jid)
            shift = get_object_or_404(Shift.objects.select_for_update(), pk=sid, job=job)
            form = Decision(request.POST)
            if not form.is_valid():
                raise ValueError("Adet ve belge satırını kontrol edin.")
            data = form.cleaned_data
            qty = data["quantity"]
            if ShiftEvent.objects.filter(token=data["token"]).exists() or shift.events.filter(
                    kind=kind, reference=data["reference"]).exists():
                raise ValueError("Bu işlem veya belge satırı daha önce kaydedildi.")
            if kind == "ship" and ShiftEvent.objects.filter(
                    shift__job=job, kind="ship", reference__iexact=data["reference"]).exists():
                raise ValueError("Bu iş emrinde belge satırı kullanıldı. Farklı bir satır girin.")
            if kind == "approve":
                if qty > shift.pending or qty > job.order.pending:
                    raise ValueError("Onay miktarı kontrol bekleyen üretimi aşıyor.")
                field = "approved"
            elif kind == "ship":
                if qty > shift.ready or qty > job.order.approved - job.order.shipped:
                    raise ValueError("Yalnızca onaylı ve henüz sevk edilmemiş ürünler gönderilebilir.")
                field = "shipped"
            else:
                raise ValueError("Geçersiz işlem.")
            for obj in (shift, job.order):
                setattr(obj, field, getattr(obj, field) + qty)
                obj.save(update_fields=[field])
            ShiftEvent.objects.create(shift=shift, actor=request.user, kind=kind, **data)
    except IntegrityError:
        messages.error(request, "Kayıt çakışması oluştu. Son hareketleri kontrol edin.")
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        request.audit_target = shift
        request.audit_completed = True
        request.audit_details = {"quantity": data["quantity"], "reference": data["reference"]}
        messages.success(request, "İşlem kaydedildi.")
    return redirect("work_order", cid=cid, jid=jid)
