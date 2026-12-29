"""Company-scoped laboratory samples, results and approved sample lots."""
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .rubber import StageForm, MixForm, can_mix, formulas
from .models import (SupplierCard, MaterialLot, LabSample, LabSampleLot, LabTestResult, Material, Product,
                     PurchaseRequest)


class LabSampleForm(forms.ModelForm):
    rubber = forms.BooleanField(label="Kauçuk numunesi · iki aşamalı test", required=False, initial=True)

    class Meta:
        model = LabSample
        fields = ["material", "product", "rubber", "supplier_card", "supplier", "pieces", "source_lot", "quantity", "unit",
                  "collected_at", "description"]
        widgets = {"collected_at": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, company, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["supplier_card"].queryset = SupplierCard.objects.filter(company=company)
        self.fields["supplier_card"].label = "Tedarikçi cari kartı"
        self.fields["supplier"].label = "Yeni tedarikçi adı (kartı yoksa)"
        self.fields["unit"].required = False
        self.fields["unit"].widget = forms.HiddenInput()
        self.fields["material"].label = "Malzeme"
        self.fields["product"].label = "Ürün"
        self.fields["material"].queryset = Material.objects.filter(company=company).order_by("code")
        self.fields["product"].queryset = Product.objects.filter(company=company).order_by("code", "name")

    def clean(self):
        data = super().clean()
        material, product = data.get("material"), data.get("product")
        if bool(material) == bool(product):
            raise forms.ValidationError("Numune tam olarak bir malzeme veya ürüne ait olmalı.")
        subject = material or product
        data["unit"] = subject.unit
        if data.get("supplier_card") and data.get("supplier"):
            self.add_error("supplier", "Kayıtlı tedarikçi seçtiğinizde yeni ad girmeyin.")
        return data


class LabResultForm(forms.ModelForm):
    class Meta:
        model = LabTestResult
        fields = ["sample", "test_name", "method", "measured_value", "unit",
                  "acceptance_criteria", "outcome", "note"]

    def __init__(self, company, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["sample"].queryset = LabSample.objects.filter(company=company, status="pending", lot__isnull=True, rubber=False)


class LabPurchaseForm(forms.Form):
    mode = forms.ChoiceField(label="Aktarım türü", choices=[
        ("existing", "Mevcut sipariş talebine kalite bağı"),
        ("new", "Bağımsız satın alma talebi oluştur"),
    ])
    purchase = forms.ModelChoiceField(queryset=PurchaseRequest.objects.none(), required=False,
                                      label="Mevcut sipariş satın alma talebi")
    quantity = forms.DecimalField(label="Bağımsız talep miktarı", min_value=Decimal("0.001"),
                                  max_digits=16, decimal_places=3, required=False)
    deadline = forms.DateField(label="İhtiyaç tarihi", widget=forms.DateInput(attrs={"type": "date"}),
                               required=False)

    def __init__(self, company, lot, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["purchase"].queryset = PurchaseRequest.objects.filter(
            company=company, material=lot.material, status="requested", lab_lot__isnull=True,
            requirement__isnull=False).select_related("requirement__order").order_by("deadline", "pk")
        self.fields["purchase"].label_from_instance = lambda p: (
            f"#{p.requirement.order.number} · {p.quantity} {p.material.get_unit_display()} · {p.deadline:%d.%m.%Y}")

    def clean(self):
        data = super().clean()
        mode, purchase = data.get("mode"), data.get("purchase")
        quantity, deadline = data.get("quantity"), data.get("deadline")
        if mode == "existing" and not purchase:
            self.add_error("purchase", "Bağlanacak mevcut satın alma talebini seçin.")
        if mode == "existing" and (quantity or deadline):
            raise forms.ValidationError("Mevcut talebe bağlarken yeni miktar/tarih girmeyin.")
        if mode == "new" and purchase:
            raise forms.ValidationError("Bağımsız talep için mevcut sipariş talebi seçmeyin.")
        if mode == "new" and not quantity:
            self.add_error("quantity", "Bağımsız talepte miktar zorunludur.")
        if mode == "new" and not deadline:
            self.add_error("deadline", "Bağımsız talepte ihtiyaç tarihi zorunludur.")
        return data


def _render(request, cid, sample_form=None, result_form=None, transfer_forms=None, error="", stage_error=None, mix_error=None):
    samples = LabSample.objects.filter(company_id=cid).select_related(
        "material", "product", "created_by", "decided_by", "lot").prefetch_related(
        "results__tested_by").order_by("-pk")
    lots = LabSampleLot.objects.filter(company_id=cid).select_related(
        "material", "product", "created_by").prefetch_related("samples").order_by("-pk")
    transfer_forms = transfer_forms or {
        lot.pk: LabPurchaseForm(request.company, lot) for lot in lots if lot.material_id and not lot.purchase_requests.exists()
    }
    for lot in lots:
        lot.purchase_form = transfer_forms.get(lot.pk)
    mixes = []
    if can_mix(request):
        for recipe in formulas(request.company):
            mixes.append(mix_error if mix_error and mix_error.recipe.pk == recipe.pk else MixForm(recipe))
    for sample in samples:
        if sample.rubber and sample.status == "pending":
            done = {r.stage for r in sample.results.all()}
            for stage in (1, 2):
                if stage not in done:
                    sample.stage_form = stage_error[1] if stage_error and stage_error[0] == sample.pk else StageForm(stage)
                    sample.stage_form.auto_id = f"s{sample.pk}_%s"
                    break
    return render(request, "laboratory.html", {
        "mixes": mixes,
        "title": "Laboratuvar", "samples": samples, "lots": lots,
        "sample_form": sample_form or LabSampleForm(request.company),
        "result_form": result_form or LabResultForm(request.company), "transfer_forms": transfer_forms,
        "error": error,
    })


@require_http_methods(["GET", "POST"])
def samples(request, cid):
    if request.method == "GET":
        return _render(request, cid)
    action = request.POST.get("action", "")
    if action in {"sample", "result"} and not request.lab_technician:
        raise PermissionDenied
    if action in {"approve", "reject", "make_lot", "purchase_transfer"} and not request.lab_approver:
        raise PermissionDenied

    if action == "mix":
        if not can_mix(request):
            raise PermissionDenied
        recipe = get_object_or_404(formulas(request.company), pk=request.POST["formula"])
        form = MixForm(recipe, request.POST)
        if not form.is_valid():
            return _render(request, cid, mix_error=form, error="Hamur kaydedilemedi. Kaynak lotları ve miktarları kontrol edin.")
        request.audit_target = form.record(request.user)
        request.audit_completed = True
        messages.success(request, "Hamur hazırlandı. Tekrar testleri için numune açıldı.")
        return redirect("laboratory", cid=cid)

    if action == "stage":
        if not request.lab_technician:
            raise PermissionDenied
        sample = get_object_or_404(LabSample, company_id=cid, pk=request.POST["sample"], rubber=True, status="pending")
        stage = 2 if sample.results.filter(stage=1).exists() else 1
        if str(stage) != request.POST.get("stage") or sample.results.filter(stage=stage).exists():
            return _render(request, cid, error="Test aşaması değişti. Kayıtları kontrol edin.")
        form = StageForm(stage, request.POST)
        if not form.is_valid():
            return _render(request, cid, stage_error=(sample.pk, form), error=f"{sample.number} test değerlerini kontrol edin.")
        form.record(sample, request.user)
        request.audit_target = sample
        request.audit_completed = True
        request.audit_details = {"stage": stage}
        return redirect("laboratory", cid=cid)

    if action == "sample":
        form = LabSampleForm(request.company, request.POST)
        if form.is_valid():
            sample = form.save(commit=False)
            if sample.supplier:
                sample.supplier_card, _ = SupplierCard.objects.get_or_create(company=request.company, name=sample.supplier)
            if sample.supplier_card:
                sample.supplier = sample.supplier_card.name
            sample.company = request.company
            sample.created_by = request.user
            sample.save()
            request.audit_target = sample
            request.audit_completed = True
            request.audit_details = {"number": sample.number, "material": sample.material_id,
                                     "product": sample.product_id, "source_lot": sample.source_lot}
            messages.success(request, f"{sample.number} numunesi kaydedildi.")
            return redirect("laboratory", cid=cid)
        request.audit_rejected = True
        return _render(request, cid, sample_form=form)

    if action == "result":
        form = LabResultForm(request.company, request.POST)
        if form.is_valid():
            result = form.save(commit=False)
            if result.sample.company_id != cid:
                raise PermissionDenied
            result.tested_by = request.user
            result.save()
            request.audit_target = result.sample
            request.audit_completed = True
            request.audit_details = {"test": result.test_name, "value": result.measured_value,
                                     "unit": result.unit, "outcome": result.outcome}
            messages.success(request, "Test sonucu kaydedildi.")
            return redirect("laboratory", cid=cid)
        request.audit_rejected = True
        return _render(request, cid, result_form=form)

    if action in {"approve", "reject"}:
        with transaction.atomic():
            sample = get_object_or_404(LabSample.objects.select_for_update(), pk=request.POST.get("sample"),
                                       company_id=cid, status="pending", lot__isnull=True)
            reason = request.POST.get("reason", "").strip()
            if action == "approve" and (not sample.results.exists() or
                                         sample.results.filter(outcome="fail").exists()):
                request.audit_rejected = True
                return _render(request, cid, error="Onay için en az bir test sonucu bulunmalı ve tüm testler uygun olmalı.")
            if action == "reject" and not reason:
                request.audit_rejected = True
                return _render(request, cid, error="Numune reddi için gerekçe girin.")
            if action == "approve" and sample.rubber:
                if set(sample.results.values_list("stage", flat=True)) != {1, 2}:
                    return _render(request, cid, error="Kabul için iki test aşaması da tamamlanmalı.")
                if sample.formula_id:
                    if not request.stock_manager or "stock" not in request.modules:
                        return _render(request, cid, error="Hamuru stoğa almak için stok yetkisi gerekir.")
                    code = f"HAM-{sample.pk:06d}"
                    if MaterialLot.objects.filter(material=sample.material, code=code).exists():
                        return _render(request, cid, error="Hamur LOT kodu zaten kullanılıyor.")
                    sample.output_lot = MaterialLot.objects.create(material=sample.material, code=code,
                                                                  available=sample.batch_quantity)
                    sample.save(update_fields=["output_lot"])
            sample.status = "approved" if action == "approve" else "rejected"
            sample.decided_by = request.user
            sample.decided_at = timezone.now()
            sample.decision_reason = reason
            sample.save(update_fields=["status", "decided_by", "decided_at", "decision_reason"])
        request.audit_target = sample
        request.audit_completed = True
        request.audit_details = {"status": sample.status, "reason": reason}
        messages.success(request, "Numune onaylandı." if action == "approve" else "Numune reddedildi.")
        return redirect("laboratory", cid=cid)

    if action == "make_lot":
        raw_ids = request.POST.getlist("samples")
        if not raw_ids or len(raw_ids) != len(set(raw_ids)):
            request.audit_rejected = True
            return _render(request, cid, error="Bir veya daha fazla farklı onaylı numune seçin.")
        with transaction.atomic():
            # company_view locks the company row for every write, serializing lot-code allocation.
            company = request.company
            # Keep the lock query on LabSample only. Nullable subject joins
            # cannot be locked by PostgreSQL FOR UPDATE unless restricted to self.
            samples = list(LabSample.objects.select_for_update().filter(
                company_id=cid, pk__in=raw_ids, status="approved", lot__isnull=True, formula__isnull=True).order_by("pk"))
            if len(samples) != len(raw_ids):
                request.audit_rejected = True
                return _render(request, cid, error="Yalnız lotlanmamış, onaylı ve bu firmaya ait numuneler seçilebilir.")
            first = samples[0]
            key = (first.material_id, first.product_id, first.unit)
            if any((sample.material_id, sample.product_id, sample.unit) != key for sample in samples):
                request.audit_rejected = True
                return _render(request, cid, error="Bir lotta yalnız aynı malzeme/ürün ve birimdeki numuneler birleştirilebilir.")
            suppliers = {sample.supplier for sample in samples}
            source_lots = {sample.source_lot for sample in samples}
            sequence = LabSampleLot.objects.filter(company=company).count() + 1
            lot = LabSampleLot.objects.create(
                company=company, code=f"LAB-{company.pk:03d}-{sequence:06d}",
                material=first.material, product=first.product,
                source_lot=first.source_lot if len(source_lots) == 1 else "", unit=first.unit,
                supplier=first.supplier if len(suppliers) == 1 else "",
                sample_quantity=sum((sample.quantity for sample in samples), Decimal("0")),
                created_by=request.user)
            LabSample.objects.filter(pk__in=[sample.pk for sample in samples]).update(lot=lot)
        request.audit_target = lot
        request.audit_completed = True
        request.audit_details = {"sample_numbers": [sample.number for sample in samples],
                                 "sample_count": len(samples), "quantity": str(lot.sample_quantity)}
        messages.success(request, f"{len(samples)} onaylı numune {lot.code} laboratuvar lotunda birleştirildi.")
        return redirect("laboratory", cid=cid)

    if action == "purchase_transfer":
        lot = get_object_or_404(LabSampleLot.objects.select_for_update(), pk=request.POST.get("lot"),
                                company_id=cid, material__isnull=False)
        if lot.purchase_requests.exists():
            request.audit_rejected = True
            return _render(request, cid, error="Bu laboratuvar lotu daha önce Satın Alma'ya aktarılmış.")
        form = LabPurchaseForm(request.company, lot, request.POST)
        if form.is_valid():
            if form.cleaned_data["mode"] == "existing":
                selected = form.cleaned_data["purchase"]
                if selected.company_id != cid or selected.material_id != lot.material_id:
                    raise PermissionDenied
                selected.lab_lot = lot
                selected.save(update_fields=["lab_lot"])
                purchase = selected
                transfer_type = "existing_requirement"
            else:
                purchase = PurchaseRequest.objects.create(
                    company=request.company, material=lot.material, lab_lot=lot,
                    quantity=form.cleaned_data["quantity"], deadline=form.cleaned_data["deadline"])
                transfer_type = "independent_request"
            request.audit_target = purchase
            request.audit_completed = True
            request.audit_details = {"type": transfer_type, "lab_lot": lot.code,
                                     "quantity": str(purchase.quantity), "material": lot.material_id}
            messages.success(request, "Laboratuvar lotu Satın Alma'ya aktarıldı.")
            return redirect("laboratory", cid=cid)
        request.audit_rejected = True
        return _render(request, cid, transfer_forms={lot.pk: form})

    request.audit_rejected = True
    return _render(request, cid, error="Laboratuvar işlemi geçersiz.")
