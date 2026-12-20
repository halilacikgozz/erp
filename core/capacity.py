"""Optional exclusive use of one work center and the job's assigned molds."""
import unicodedata

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import CapacitySlot, WorkOrder


def center_key(label):
    text = unicodedata.normalize("NFKC", label).casefold().replace("i\u0307", "i").replace("ı", "i")
    return " ".join(text.split())


class SlotForm(forms.ModelForm):
    class Meta:
        model = CapacitySlot
        fields = ["starts", "ends"]
        widgets = {field: forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"})
                   for field in fields}


def slots(cid):
    return CapacitySlot.objects.filter(job__order__company_id=cid).select_related("job__order", "actor")


def book(request, job):
    # All writes through company_view lock the same company row before checking overlap.
    form = SlotForm(request.POST)
    if not form.is_valid():
        start, end = form.cleaned_data.get("starts"), form.cleaned_data.get("ends")
        if start and end and end <= start:
            raise ValueError("Bitiş başlangıçtan sonra olmalı.")
        raise ValueError("Geçerli bir başlangıç ve bitiş girin.")
    slot = form.save(commit=False)
    if slot.ends <= slot.starts:
        raise ValueError("Bitiş başlangıçtan sonra olmalı.")
    if timezone.localdate(slot.ends) > job.deadline:
        raise ValueError("Zaman aralığı iş emri bitiş tarihini aşamaz.")
    slot.center_key = center_key(job.center)
    if not slot.center_key or len(slot.center_key) > 300:
        raise ValueError("İş merkezi adı uygun değil.")
    if job.slots.filter(cancelled_at=None).exists():
        raise ValueError("Önce mevcut zaman kaydını iptal edin.")
    molds = job.order.mold_requirements.filter(mold__company_id=request.company.pk).values("mold_id")
    overlap = slots(request.company.pk).filter(cancelled_at=None, job__cancelled_at=None,
                                              starts__lt=slot.ends, ends__gt=slot.starts)
    collision = overlap.filter(Q(center_key=slot.center_key) |
                               Q(job__order__mold_requirements__mold_id__in=molds)).first()
    if collision:
        raise ValueError(f"İş merkezi veya kalıp {collision.job.number} için ayrılmış.")
    slot.job = job
    slot.actor = request.user
    slot.save()


@require_POST
def change(request, cid, jid):
    if not request.manager:
        raise PermissionDenied
    job = get_object_or_404(WorkOrder.objects.select_related("order"), pk=jid, order__company_id=cid)
    try:
        if job.cancelled_at or job.order.started:
            raise ValueError("İptal edilmiş veya başlamış emrin zamanı değiştirilemez.")
        if request.POST.get("action") == "book":
            book(request, job)
        elif request.POST.get("action") == "remove":
            slot_id = forms.IntegerField(min_value=1, max_value=2147483647).clean(request.POST.get("slot"))
            slot = get_object_or_404(job.slots, pk=slot_id, cancelled_at=None)
            reason = request.POST.get("reason", "").strip()
            if not 1 <= len(reason) <= 250:
                raise ValueError("İptal gerekçesi girin (en fazla 250 karakter).")
            slot.cancelled_at = timezone.now()
            slot.cancelled_by = request.user
            slot.reason = reason
            slot.save(update_fields=["cancelled_at", "cancelled_by", "reason"])
        else:
            raise ValueError("Geçersiz işlem.")
        request.audit_target = job
        request.audit_completed = True
    except forms.ValidationError:
        messages.error(request, "Geçerli bir zaman kaydı seçin.")
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Kapasite planı güncellendi.")
    return redirect("work_order", cid=cid, jid=jid)


class Filters(forms.Form):
    day = forms.DateField(label="Gün", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    center = forms.CharField(label="İş merkezi", max_length=100, required=False)
    cancelled = forms.BooleanField(label="İptalleri göster", required=False)


@require_GET
def calendar(request, cid):
    filters = Filters(request.GET)
    qs = slots(cid).prefetch_related("job__order__mold_requirements__mold").order_by("starts", "pk")
    if filters.is_valid():
        data = filters.cleaned_data
        if not data["cancelled"]:
            qs = qs.filter(cancelled_at=None, job__cancelled_at=None)
        if data["day"]:
            qs = qs.filter(starts__date__lte=data["day"]).filter(
                Q(ends__date__gt=data["day"]) | Q(ends__date=data["day"], ends__time__gt="00:00"))
        if data["center"]:
            qs = qs.filter(center_key__contains=center_key(data["center"]))
    else:
        qs = qs.none()
    return render(request, "capacity.html", dict(title="Kapasite takvimi", filters=filters,
                  page=Paginator(qs, 30).get_page(request.GET.get("page"))))
