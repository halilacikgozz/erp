"""Company-scoped laboratory samples, results and approved sample lots."""
from decimal import Decimal

from django.core.paginator import Paginator
from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .rubber import LimitForm, STAGES, StageForm, MixForm, can_mix, formulas
from .models import (LabLimit, SupplierCard, MaterialLot, LabSample, LabSampleLot, LabTestResult, Material, Product,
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
        self.fields["collected_at"].initial = timezone.localdate
        self.fields["collected_at"].widget.format = "%Y-%m-%d"
        self.fields["product"].label_from_instance = lambda item: f"{item.name} ({item.unit})"
        self.fields["quantity"].label = "Numune miktarı (kart biriminde)"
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
        if data.get("collected_at") and data["collected_at"] > timezone.localdate():
            self.add_error("collected_at", "Numune tarihi gelecekte olamaz.")
        material, product = data.get("material"), data.get("product")
        if bool(material) == bool(product):
            raise forms.ValidationError("Malzeme veya ürün kartlarından yalnızca birini seçin.")
        subject = material or product
        data["unit"] = subject.unit
        if material and material.lab_required and not data.get("rubber"):
            self.add_error("rubber", "Bu malzeme için iki aşamalı test gerekir.")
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
        self.fields["sample"].widget = forms.HiddenInput()
        self.fields["outcome"].label = "Test sonucu"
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
        self.auto_id = f"lot{lot.pk}_%s"
        self.fields["mode"].initial = "new"
        self.fields["quantity"].label = f"Tedarik miktarı ({lot.unit})"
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


def _show_tests(cid, sample):
    url = reverse("laboratory", args=[cid])
    return redirect(f"{url}?sample={sample.pk}")


def _ready(sample):
    results = list(sample.results.all())
    if not results or any(r.outcome != "pass" for r in results):
        return False
    if not sample.rubber:
        return True
    expected = [(stage, name) for stage, tests in STAGES.items() for name, unit in tests]
    return sorted((r.stage or 0, r.test_name) for r in results) == sorted(expected)


def _state(sample):
    results = list(sample.results.all())
    if sample.status != "pending":
        return sample.get_status_display(), None
    if any(r.outcome != "pass" for r in results):
        extra = sample.rubber and len(results) == len(STAGES[1]) and all(r.stage == 1 for r in results)
        return "Uygun değil · ret bekliyor", 2 if extra else None
    if sample.rubber:
        for stage, tests in STAGES.items():
            actual = [r.test_name for r in results if r.stage == stage]
            if not actual:
                return ("Fiziksel testler" if stage == 1 else "Reometre testleri"), stage
            if sorted(actual) != sorted(name for name, unit in tests):
                return "Eksik ölçüm · kontrol gerekli", None
    return ("Onay bekliyor" if results else "Test bekliyor"), None


def _render(request, cid, sample_form=None, result_form=None, transfer_forms=None, error="", stage_error=None, mix_error=None):
    action = request.POST.get("action")
    tab = request.GET.get("tab", "samples")
    if action == "limit":
        tab = "limits"
    elif action in ("make_lot", "purchase_transfer"):
        tab = "lots"
    elif action == "mix":
        tab = "mix"
    elif sample_form is not None:
        tab = "new"
    elif action:
        tab = "samples"
    if error or action:
        request.audit_rejected = True
    samples = LabSample.objects.filter(company_id=cid).select_related(
        "material", "product", "created_by", "decided_by", "lot", "output_lot", "formula"
    ).prefetch_related("results__tested_by").order_by("-pk")
    context = {"title": "Laboratuvar", "tab": tab, "error": error, "mix_access": can_mix(request)}
    if tab == "limits" and request.lab_approver:
        form = LimitForm(request.company, request.POST if action == "limit" else None)
        if action == "limit" and form.is_valid():
            data = form.cleaned_data
            rule, _ = LabLimit.objects.update_or_create(
                company_id=cid, subject=data["subject"], name=data["name"],
                defaults={"minimum": data["minimum"], "maximum": data["maximum"]})
            request.audit_target = rule
            request.audit_completed = True
            request.audit_rejected = False
            request.audit_details = {k: str(v) for k, v in data.items()}
            messages.success(request, "Kabul aralığı yeni testler için kaydedildi.")
            return redirect(reverse("laboratory", args=[cid]) + "?tab=limits")
        labels = dict(form.fields["subject"].choices)
        context["limits"] = [(labels.get(rule.subject), rule) for rule in LabLimit.objects.filter(
            company_id=cid).order_by("subject", "name")]
        context["limit_form"] = form
    elif tab == "lots":
        lots = LabSampleLot.objects.filter(company_id=cid).select_related(
            "material", "product", "created_by").prefetch_related("samples", "purchase_requests").order_by("-pk")
        page_number = request.GET.get("page")
        focus = request.GET.get("focus", "")
        if focus.isdecimal() and len(focus) <= 18:
            page_number = lots.filter(pk__gt=int(focus)).count() // 25 + 1
        page = Paginator(lots, 25).get_page(page_number)
        selected = request.POST.get("lot") or request.GET.get("transfer")
        for lot in page:
            if request.lab_approver and "purchasing" in request.modules and lot.material_id and not lot.purchase_requests.exists():
                lot.transfer_allowed = True
                if selected == str(lot.pk):
                    lot.purchase_form = (transfer_forms or {}).get(lot.pk) or LabPurchaseForm(request.company, lot)
        context.update(lots=page, eligible=samples.filter(status="approved", lot=None, formula=None))
    elif tab == "mix" and can_mix(request):
        context["mixes"] = [mix_error if mix_error and mix_error.recipe.pk == recipe.pk else MixForm(recipe)
                            for recipe in formulas(request.company)]
    elif tab == "new" and request.lab_technician:
        edit = request.POST.get("edit") or request.GET.get("edit")
        instance = None
        if edit and edit.isdecimal() and len(edit) <= 18:
            instance = get_object_or_404(samples, pk=edit, status="pending", formula=None, results=None)
        context.update(edit=instance, sample_form=sample_form or LabSampleForm(request.company, instance=instance,
            initial={"supplier": ""} if instance and instance.supplier_card_id else {}))
    else:
        selected = request.POST.get("sample") or request.GET.get("sample")
        current = None
        for item in samples:
            item.progress, item.next_stage = _state(item)
            if str(item.pk) == selected or (not selected and not current and item.status == "pending"):
                current = item
        if not selected and not current:
            current = next(iter(samples), None)
        if current:
            current.ready = _ready(current)
            current.failed = any(r.outcome == "fail" for r in current.results.all())
            current.results_list = sorted(current.results.all(), key=lambda result: result.pk)
            if current.next_stage:
                current.stage_form = stage_error[1] if stage_error else StageForm(current.next_stage, sample=current)
            if not current.rubber:
                context["result_form"] = result_form or LabResultForm(request.company, initial={"sample": current.pk})
        context.update(tab="samples", samples=samples, current=current)
    return render(request, "laboratory.html", context)


@require_http_methods(["GET", "POST"])
def samples(request, cid):
    if request.method == "GET":
        return _render(request, cid)
    action = request.POST.get("action", "")
    for key in ("sample", "formula", "lot", "edit"):
        value = request.POST.get(key)
        if value and (not value.isdecimal() or len(value) > 18):
            return _render(request, cid, error="Kayıt seçimini kontrol edin.")
    if action in {"sample", "result"} and not request.lab_technician:
        raise PermissionDenied
    if action in {"approve", "reject", "make_lot", "purchase_transfer"} and not request.lab_approver:
        raise PermissionDenied

    if action == "limit":
        if not request.lab_approver:
            raise PermissionDenied
        return _render(request, cid)
    if action == "purchase_transfer" and "purchasing" not in request.modules:
        raise PermissionDenied
    if action == "mix":
        if not can_mix(request):
            raise PermissionDenied
        recipe = get_object_or_404(formulas(request.company), pk=request.POST.get("formula"))
        form = MixForm(recipe, request.POST)
        if not form.is_valid():
            return _render(request, cid, mix_error=form, error="Hamur kaydedilemedi. Kaynak lotları ve miktarları kontrol edin.")
        request.audit_target = form.record(request.user)
        request.audit_completed = True
        messages.success(request, "Hamur hazırlandı. Tekrar testleri için numune açıldı.")
        return _show_tests(cid, request.audit_target)

    if action == "stage":
        if not request.lab_technician:
            raise PermissionDenied
        sample = get_object_or_404(LabSample, company_id=cid, pk=request.POST.get("sample"), rubber=True, status="pending")
        _, stage = _state(sample)
        if not stage or str(stage) != request.POST.get("stage") or sample.results.filter(stage=stage).exists():
            return _render(request, cid, error="Test aşaması değişti. Kayıtları kontrol edin.")
        form = StageForm(stage, request.POST, sample)
        valid = form.is_valid()
        earliest = sample.collected_at
        if stage == 2:
            earliest = max([earliest] + [r.measured_on for r in sample.results.all() if r.measured_on])
        if valid and form.cleaned_data["date"] < earliest:
            form.add_error("date", f"Test tarihi {earliest:%d.%m.%Y} öncesinde olamaz.")
        if form.errors:
            return _render(request, cid, stage_error=(sample.pk, form), error=f"{sample.number} test değerlerini kontrol edin.")
        form.record(sample, request.user)
        request.audit_target = sample
        request.audit_completed = True
        request.audit_details = {"stage": stage, "outcome": form.cleaned_data["outcome"]}
        messages.success(request, f"{sample.number} · {stage}. aşama kaydedildi.")
        return _show_tests(cid, request.audit_target)

    if action == "sample":
        instance = None
        if request.POST.get("edit"):
            instance = get_object_or_404(LabSample.objects, company_id=cid, pk=request.POST["edit"],
                                         status="pending", formula=None, results=None)
        form = LabSampleForm(request.company, request.POST, instance=instance)
        if form.is_valid():
            sample = form.save(commit=False)
            if sample.supplier:
                sample.supplier_card, _ = SupplierCard.objects.get_or_create(company=request.company, name=sample.supplier)
            if sample.supplier_card:
                sample.supplier = sample.supplier_card.name
            sample.company = request.company
            if not instance:
                sample.created_by = request.user
            sample.save()
            request.audit_target = sample
            request.audit_completed = True
            request.audit_details = {"number": sample.number, "material": sample.material_id,
                                     "product": sample.product_id, "source_lot": sample.source_lot}
            messages.success(request, f"{sample.number} numunesi kaydedildi.")
            return _show_tests(cid, request.audit_target)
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
            return _show_tests(cid, result.sample)
        request.audit_rejected = True
        return _render(request, cid, result_form=form, error="Test kaydedilemedi. Alanları kontrol edin.")

    if action in {"approve", "reject"}:
        with transaction.atomic():
            sample = get_object_or_404(LabSample.objects.select_for_update(), pk=request.POST.get("sample"),
                                       company_id=cid)
            if sample.status != "pending" or sample.lot_id:
                return _render(request, cid, error="Bu numune daha önce karara bağlandı.")
            reason = request.POST.get("reason", "").strip() if action == "reject" else ""
            if action == "approve" and sample.material_id and sample.material.lab_required and not sample.rubber:
                return _render(request, cid, error="Bu malzeme için iki aşamalı test gerekir.")
            if action == "approve" and (sample.collected_at > timezone.localdate() or
                    sample.results.filter(measured_on__gt=timezone.localdate()).exists()):
                return _render(request, cid, error="Gelecek tarihli kayıt onaylanamaz.")
            if action == "approve" and not _ready(sample):
                request.audit_rejected = True
                return _render(request, cid, error="Onay için gerekli testleri tamamlayın. Tüm sonuçlar uygun olmalı.")
            if action == "reject" and (not reason or len(reason) > 500):
                request.audit_rejected = True
                return _render(request, cid, error="Numune reddi için gerekçe girin.")
            if action == "approve" and sample.formula_id:
                if not request.stock_manager or "stock" not in request.modules:
                    return _render(request, cid, error="Hamuru stoğa almak için stok yetkisi gerekir.")
                if sum(row.quantity for row in sample.inputs.all()) < sample.batch_quantity:
                    return _render(request, cid, error="Girdi toplamı hamur miktarını karşılamıyor.")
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
        return _show_tests(cid, sample)

    if action == "make_lot":
        raw_ids = request.POST.getlist("samples")
        if not raw_ids or not all(i.isdecimal() and len(i) < 19 for i in raw_ids) or len(raw_ids) != len(set(raw_ids)):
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
        return redirect(reverse("laboratory", args=[cid]) + "?tab=lots")

    if action == "purchase_transfer":
        lot = get_object_or_404(LabSampleLot.objects.select_for_update(), pk=request.POST.get("lot"),
                                company_id=cid, material__isnull=False)
        if lot.purchase_requests.exists():
            request.audit_rejected = True
            return _render(request, cid, error="Bu laboratuvar lotu daha önce Satın Alma'ya aktarılmış.")
        if not lot.samples.exclude(supplier="").exists():
            return _render(request, cid, error="Tedarik için tedarikçisi belirtilmiş onaylı numune gerekir.")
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
            return redirect(reverse("laboratory", args=[cid]) + "?tab=lots")
        request.audit_rejected = True
        return _render(request, cid, transfer_forms={lot.pk: form})

    request.audit_rejected = True
    return _render(request, cid, error="Laboratuvar işlemi geçersiz.")
