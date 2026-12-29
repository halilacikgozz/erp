"""Company-scoped purchase register and outstanding delivery balances."""
from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import F, Q, Sum, Case, When, Value, DecimalField
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import PurchaseRequest, PlannedOperation
from .operation_lists import columns
from .order_list import export_rows


class Search(forms.Form):
    q = forms.CharField(label="Sipariş veya malzeme", required=False, max_length=100)
    supplier = forms.CharField(label="Tedarikçi", required=False, max_length=150)
    state = forms.ChoiceField(label="Durum", required=False, choices=[
        ("", "Tümü"), ("requested", "Talep edildi"), ("ordered", "Sipariş verildi"),
        ("pending", "Kontrol bekliyor"), ("late", "Teslim gecikti"),
        ("rejected", "Ret kaydı var"), ("received", "Teslim alındı"), ("closed", "Kalanı kapatıldı")])
    start = forms.DateField(label="İlk ihtiyaç tarihi", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(label="Son ihtiyaç tarihi", required=False, widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        data = super().clean()
        if data.get("start") and data.get("end") and data["start"] > data["end"]:
            raise forms.ValidationError("Başlangıç tarihi bitişten sonra olamaz.")
        return data


def scoped(cid):
    return PurchaseRequest.objects.filter(company_id=cid, material__company_id=cid)


def balances(cid):
    pending = Q(receipts__accepted__isnull=True)
    return scoped(cid).select_related("requirement__order", "material", "lab_lot").annotate(
        pending_qty=Sum("receipts__quantity", filter=pending, default=0),
        accepted_qty=Sum("receipts__accepted", default=0),
        rejected_qty=Sum(F("receipts__quantity") - F("receipts__accepted"), default=0),
    ).annotate(open_qty=Case(When(status="closed", then=Value(0)),
            default=F("quantity") - F("pending_qty") - F("accepted_qty"),
            output_field=DecimalField(max_digits=16, decimal_places=3)))


def filtered(qs, data, today):
    if term := data["q"]:
        qs = qs.filter(Q(requirement__order__number__icontains=term) |
                       Q(material__code__icontains=term) | Q(material__name__icontains=term) |
                       Q(lab_lot__code__icontains=term))
    if data["supplier"]:
        qs = qs.filter(supplier__icontains=data["supplier"])
    if data["start"]:
        qs = qs.filter(deadline__gte=data["start"])
    if data["end"]:
        qs = qs.filter(deadline__lte=data["end"])
    state = data["state"]
    if state:
        qs = qs.filter({"pending": Q(pending_qty__gt=0), "rejected": Q(rejected_qty__gt=0),
                        "late": Q(deadline__lt=today, open_qty__gt=0)}.get(state, Q(status=state)))
    return qs


def cells(purchase, chosen):
    material = purchase.material
    order_number = purchase.requirement.order.number if purchase.requirement_id else "Laboratuvar"
    values = dict(number=order_number, code=material.code, material=material.name,
                  supplier=purchase.supplier or "—", status=purchase.get_status_display(),
                  deadline=purchase.deadline.strftime("%d.%m.%Y"), unit=material.get_unit_display(),
                  quantity=purchase.quantity, accepted=purchase.accepted_qty,
                  rejected=purchase.rejected_qty, pending=purchase.pending_qty, remaining=purchase.open_qty)
    return [values[c["key"]] for c in chosen]


@require_GET
def register(request, cid):
    _, chosen, personal = columns(request, "purchasing")
    today = timezone.localdate()
    search = Search(request.GET)
    qs = balances(cid).order_by("deadline", "pk")
    if search.is_valid():
        qs = filtered(qs, search.cleaned_data, today)
        if request.GET.get("export") == "csv":
            return export_rows("satinalma", chosen, (cells(p, chosen) for p in qs.iterator()))
    else:
        qs = qs.none()
    page = Paginator(qs, 25).get_page(request.GET.get("page"))
    rows = [(p, cells(p, chosen)) for p in page]
    services = PlannedOperation.objects.filter(order__company_id=cid, kind="external").select_related(
        "order").order_by("completed", "deadline", "pk")
    return render(request, "purchasing.html", dict(
        title="Satın alma", filters=search, rows=rows, page=page, today=today,
        columns=chosen, personal=personal, external=Paginator(services, 20).get_page(request.GET.get("services"))))


@require_POST
def place(request, cid, pid):
    purchase = get_object_or_404(scoped(cid).select_for_update(), pk=pid)
    if not request.purchase_approver:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    supplier = request.POST.get("supplier", "").strip()
    if request.POST.get("action") == "close":
        reason = request.POST.get("reason", "").strip()
        if (purchase.status not in ("ordered", "requested") or purchase.receipts.filter(accepted=None).exists()
                or not 3 <= len(reason) <= 250 or not purchase.requirement_id):
            messages.error(request, "Açık sipariş talebi, sonuçlanmış teslimler ve kapatma gerekçesi gerekir.")
        else:
            purchase.status = "closed"
            purchase.closing_reason = reason
            purchase.save(update_fields=["status", "closing_reason"])
            request.audit_completed = True
            request.audit_target = purchase
            request.audit_details = {"reason": reason}
            messages.success(request, "Kalan tedarik kapatıldı. Planlamada stok ayırabilirsiniz.")
        return redirect("purchasing", cid=cid)
    if purchase.status != "requested":
        messages.error(request, "Bu talep daha önce siparişe dönüştürüldü.")
    elif not supplier or len(supplier) > 150:
        messages.error(request, "Tedarikçi adı girin (en fazla 150 karakter).")
    else:
        if purchase.lab_lot_id and not purchase.lab_lot.samples.filter(
                supplier__iexact=supplier, status="approved").exists():
            messages.error(request, "Bu tedarikçi için onaylı numune yok. Lotun onaylı tedarikçisini seçin.")
            return redirect("purchasing", cid=cid)
        if purchase.material.lab_required and not purchase.lab_lot_id:
            messages.error(request, "Önce laboratuvar lotunu bu talebe bağlayın.")
            return redirect("purchasing", cid=cid)
        purchase.supplier = supplier
        purchase.status = "ordered"
        purchase.save(update_fields=["supplier", "status"])
        request.audit_target = purchase
        request.audit_completed = True
        request.audit_details = {"supplier": supplier, "quantity": str(purchase.quantity)}
        messages.success(request, "Sipariş kaydedildi.")
    return redirect("purchasing", cid=cid)
