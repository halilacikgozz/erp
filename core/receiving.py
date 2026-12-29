"""Gelen miktar karantinadadır. Kontrol onayında doğrudan ilgili ihtiyaca ayrılır."""
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import MaterialAllocation, MaterialLot, PurchaseRequest, Receipt


class DeliveryForm(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = ["reference", "lot_code", "quantity"]

    def clean_quantity(self):
        value = self.cleaned_data["quantity"]
        if value <= 0:
            raise forms.ValidationError("Teslim miktarı pozitif olmalı.")
        return value


class InspectionForm(forms.Form):
    accepted = forms.DecimalField(label="Kabul miktarı", min_value=Decimal(0), max_digits=16, decimal_places=3)
    reason = forms.CharField(label="Ret gerekçesi", max_length=250, required=False)


def outstanding(purchase):
    # Rejected deliveries can be replaced. Pending amounts block over-delivery.
    return purchase.quantity - sum(
        r.quantity if r.accepted is None else r.accepted for r in purchase.receipts.all()
    )


def queue(request, cid, error=""):
    orders = PurchaseRequest.objects.filter(
        company_id=cid, material__company_id=cid,
        status__in=["ordered", "received"],
    ).select_related("requirement__order", "material", "lab_lot").prefetch_related(
        "receipts__received_by", "receipts__inspected_by"
    ).order_by("deadline", "pk")
    for purchase in orders:
        purchase.remaining = outstanding(purchase)
    return render(request, "receiving.html", {
        "title": "Mal kabul ve giriş kalite", "orders": orders, "error": error,
        "writable": {"stock", "purchasing"}.issubset(request.modules),
    })


@require_POST
@transaction.atomic
def deliver(request, cid, pid):
    if not request.receiver:
        raise PermissionDenied
    purchase = get_object_or_404(PurchaseRequest.objects.select_for_update(), pk=pid,
                                 company_id=cid, material__company_id=cid)
    form = DeliveryForm(request.POST)
    if not form.is_valid():
        return queue(request, cid, "Belge, lot ve pozitif teslim miktarını kontrol edin.")
    receipt = form.save(commit=False)
    if purchase.receipts.filter(reference=receipt.reference).exists():
        return queue(request, cid, "Bu belgenin satırı daha önce kaydedilmiş.")
    if purchase.status != "ordered" or receipt.quantity > outstanding(purchase):
        return queue(request, cid, "Gelen miktar açık siparişi aşıyor veya teslim kapalı.")
    if purchase.material.whole_units and receipt.quantity != int(receipt.quantity):
        return queue(request, cid, "Teslim miktarı tam birim olmalı.")
    receipt.purchase = purchase
    receipt.received_by = request.user
    receipt.save()
    request.audit_target = receipt
    request.audit_completed = True
    request.audit_details = {"reference": receipt.reference, "lot_code": receipt.lot_code,
                             "quantity": str(receipt.quantity)}
    messages.success(request, "Teslim kaydedildi. Malzeme giriş kalite kontrolünü bekliyor.")
    return redirect("receiving", cid=cid)


@require_POST
@transaction.atomic
def inspect(request, cid, rid):
    if not request.inspector:
        raise PermissionDenied
    receipt = get_object_or_404(Receipt.objects.select_for_update(), pk=rid,
                                purchase__company_id=cid, purchase__material__company_id=cid)
    purchase = PurchaseRequest.objects.select_for_update().get(pk=receipt.purchase_id)
    if receipt.accepted is not None or purchase.status != "ordered":
        return queue(request, cid, "Bu teslim zaten sonuçlandı.")
    form = InspectionForm(request.POST)
    if not form.is_valid():
        return queue(request, cid, "Kabul miktarını ve ret gerekçesini kontrol edin.")
    accepted = form.cleaned_data["accepted"]
    reason = form.cleaned_data["reason"]
    if accepted > receipt.quantity or (purchase.requirement_id and accepted > purchase.requirement.shortage):
        return queue(request, cid, "Kabul miktarı teslimi veya kalan ihtiyacı aşıyor.")
    if accepted < receipt.quantity and not reason:
        return queue(request, cid, "Reddedilen miktar için gerekçe yazın.")
    if accepted and purchase.material.whole_units and accepted != int(accepted):
        return queue(request, cid, "Bu malzeme için tam birim kabul edin.")
    if accepted and (purchase.lab_lot_id or purchase.material.lab_required):
        if not purchase.lab_lot_id or not purchase.lab_lot.samples.filter(
                supplier__iexact=purchase.supplier, status="approved").exists():
            return queue(request, cid, "Bu tedarikçi için onaylı laboratuvar bağı gerekiyor.")
    if accepted:
        # Order-bound deliveries are held for allocation; independent purchase
        # quantities enter free stock after acceptance.
        lot = MaterialLot.objects.create(material=purchase.material, code=receipt.lot_code,
                                         available=0 if purchase.requirement_id else accepted)
        receipt.stock_lot = lot
        if purchase.requirement_id:
            receipt.allocation = MaterialAllocation.objects.create(
                requirement=purchase.requirement, lot=lot, quantity=accepted
            )
    receipt.accepted = accepted
    receipt.reason = reason
    receipt.inspected_by = request.user
    receipt.inspected_at = timezone.now()
    receipt.save()
    request.audit_target = receipt
    request.audit_completed = True
    request.audit_details = {"accepted": str(accepted), "rejected": str(receipt.quantity - accepted),
                             "reason": reason}
    if outstanding(purchase) == 0 and not purchase.receipts.filter(accepted=None).exists():
        purchase.status = "received"
        purchase.save(update_fields=["status"])
    messages.success(request, "Kontrol kaydedildi. Kabul edilen miktar stok lotuna aktarıldı." +
                     (" Sipariş ihtiyacına ayrıldı." if purchase.requirement_id else ""))
    return redirect("receiving", cid=cid)
