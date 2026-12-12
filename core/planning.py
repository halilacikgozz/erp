"""Siparişe bağlı planlama; stok ayırma ve talepler atomik yürütülür."""
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from .models import (Order, RecipeLine, MaterialRequirement, MaterialAllocation,
                     MaterialLot, PurchaseRequest, MoldRequirement, Mold, PlannedOperation)


def positive(value):
    try:
        result = Decimal(value)
        if not result.is_finite() or result <= 0 or result > Decimal("999999999.999") or result.as_tuple().exponent < -3:
            raise ValueError
        return result
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Miktar pozitif olmalı ve en fazla üç ondalık basamak içermeli.")


@transaction.atomic
def send_to_planning(cid, oid):
    order = get_object_or_404(Order.objects.select_for_update(), company_id=cid, pk=oid)
    if order.stage != "draft":
        return
    if not order.company.manufacturing or order.started:
        raise ValueError("Yalnızca üretimi başlamamış fabrika siparişleri planlamaya gönderilebilir.")
    lines = list(RecipeLine.objects.filter(product=order.product).select_related("material"))
    if not lines:
        raise ValueError("Önce ürünün reçetesine en az bir malzeme ekleyin.")
    for line in lines:
        if line.material.company_id != cid:
            raise ValueError("Reçete malzemesi bu firmaya ait değil.")
        quantity = line.quantity * order.quantity
        if quantity > Decimal("9999999999999.999"):
            raise ValueError("Toplam ihtiyaç desteklenen miktarı aşıyor.")
        MaterialRequirement.objects.create(order=order, material=line.material, quantity=quantity)
    order.stage = "planning"
    order.sent_at = timezone.now()
    order.save(update_fields=["stage", "sent_at"])


@transaction.atomic
def reserve(cid, oid, rid, lid, amount):
    order = get_object_or_404(Order.objects.select_for_update(), company_id=cid, pk=oid, stage="planning")
    requirement = get_object_or_404(MaterialRequirement, pk=rid, order=order)
    lot = get_object_or_404(MaterialLot.objects.select_for_update(), pk=lid, material=requirement.material)
    amount = positive(amount)
    if PurchaseRequest.objects.filter(requirement=requirement).exclude(status="received").exists():
        raise ValueError("Bu ihtiyaç için açık satın alma talebi var; tekrar stok ayırmayın.")
    if amount > requirement.shortage or amount > lot.available:
        raise ValueError("Miktar, kalan ihtiyacı veya lotun serbest stok miktarını aşıyor.")
    lot.available -= amount
    lot.save(update_fields=["available"])
    MaterialAllocation.objects.create(requirement=requirement, lot=lot, quantity=amount)


@transaction.atomic
def request_purchase(cid, oid, rid, deadline):
    order = get_object_or_404(Order.objects.select_for_update(), company_id=cid, pk=oid, stage="planning")
    req = get_object_or_404(MaterialRequirement, pk=rid, order=order)
    if deadline > order.due:
        raise ValueError("İhtiyaç tarihi sipariş termininden sonra olamaz.")
    if req.shortage <= 0:
        raise ValueError("Bu ihtiyaç stoktan tamamen karşılanmış.")
    if PurchaseRequest.objects.filter(requirement=req).exists():
        raise ValueError("Bu ihtiyaç zaten satın almaya gönderilmiş.")
    PurchaseRequest.objects.create(requirement=req, quantity=req.shortage, deadline=deadline)
