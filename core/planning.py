"""Siparişe bağlı planlama; stok ayırma ve talepler atomik yürütülür."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from django.db import transaction
from .recipe_rules import amount_for, valid_on, check_mass
from .modules import active_modules
from .order_schema import OrderSchema
from django.shortcuts import get_object_or_404
from django.utils import timezone
from .models import (Order, RecipeLine, OrderRecipeLine, RecipeComponent, MaterialRequirement, MaterialAllocation,
                     MaterialLot, PurchaseRequest, MoldRequirement, Mold, PlannedOperation, ProductRecipe)


def positive(value):
    try:
        result = Decimal(value)
        if not result.is_finite() or result <= 0 or result > Decimal("999999999.999") or result.as_tuple().exponent < -3:
            raise ValueError
        return result
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Miktar pozitif olmalı ve en fazla üç ondalık basamak içermeli.")


@transaction.atomic
def send_to_planning(cid, oid, modules=None):
    order = get_object_or_404(Order.objects.select_for_update(), company_id=cid, pk=oid)
    if order.stage != "draft":
        return False
    if not order.product.is_active:
        raise ValueError("Pasif ürün planlamaya gönderilemez.")
    if "planning" not in active_modules(order.company) or order.started:
        raise ValueError("Yalnızca üretimi başlamamış siparişler planlamaya gönderilebilir.")
    missing = OrderSchema(order.company, modules).missing(order)
    if missing:
        raise ValueError("Planlama öncesi zorunlu alanları tamamlayın: " + ", ".join(missing))
    custom_lines = list(order.recipe_lines.select_related("material").order_by("pk"))
    selected = order.selected_recipe
    if selected and (selected.company_id != cid or selected.state != "active"):
        raise ValueError("Seçilen reçete bu firmaya ait değil veya yürürlükte değil.")
    if selected and not valid_on(selected, order.due):
        raise ValueError("Reçete sipariş termininde geçerli değil.")
    if selected and selected.output_unit != order.product.unit:
        raise ValueError("Seçilen reçete çıktı birimi ürünün satış birimiyle eşleşmiyor.")
    if selected and not order.recipe_lines.exists():
        link = ProductRecipe.objects.filter(product=order.product, recipe=selected).first()
        if not link:
            raise ValueError("Seçilen reçete sipariş ürününe bağlı değil.")
        if ((link.effective_from and link.effective_from > order.due) or
                (link.effective_until and link.effective_until < order.due)):
            raise ValueError("Seçilen reçete sipariş termininde geçerli değil.")
    components = list(RecipeComponent.objects.filter(recipe=selected).select_related("material").order_by("pk")) if selected else []
    legacy_lines = [] if selected or order.product.recipe_links.exists() else list(
        RecipeLine.objects.filter(product=order.product).select_related("material"))
    is_component = bool(selected and components)
    lines = components if is_component else (custom_lines or legacy_lines)
    if not lines:
        raise ValueError("Önce siparişe özel veya ürün varsayılan reçeteye en az bir malzeme ekleyin.")
    if is_component:
        check_mass(selected, components)
    for line in lines:
        if line.material.company_id != cid:
            raise ValueError("Reçete malzemesi bu firmaya ait değil.")
        if is_component:
            quantity = amount_for(line, order.quantity, selected.output_quantity)
            if quantity <= 0:
                raise ValueError(f"{line.material.code} ihtiyacı 0,001 {line.material.unit} altında. Baz miktarı kontrol edin.")
        else:
            quantity = line.quantity * order.quantity
            if line.material.whole_units:
                from decimal import ROUND_CEILING
                quantity = quantity.to_integral_value(rounding=ROUND_CEILING)
        if quantity > Decimal("9999999999999.999"):
            raise ValueError("Toplam ihtiyaç desteklenen miktarı aşıyor.")
        MaterialRequirement.objects.create(order=order, material=line.material, quantity=quantity)
    order.stage = "planning"
    order.sent_at = timezone.now()
    order.save(update_fields=["stage", "sent_at"])
    return True


@transaction.atomic
def reserve(cid, oid, rid, lid, amount):
    order = get_object_or_404(Order.objects.select_for_update(), company_id=cid, pk=oid, stage="planning")
    if order.work_orders.filter(cancelled_at=None).exists():
        raise ValueError("Açık iş emri varken rezervasyon değiştirilemez.")
    if not {"stock", "planning"}.issubset(active_modules(order.company)):
        raise ValueError("Stok veya planlama kapalı.")
    requirement = get_object_or_404(MaterialRequirement, pk=rid, order=order, material__company_id=cid)
    lot = get_object_or_404(MaterialLot.objects.select_for_update(), pk=lid, material=requirement.material)
    if requirement.material.lab_required and not lot.has_quality_source:
        raise ValueError("Bu kart için laboratuvar onaylı lot seçin.")
    amount = positive(amount)
    if requirement.material.whole_units and amount != int(amount):
        raise ValueError("Tam birim ayırın.")
    if PurchaseRequest.objects.filter(requirement=requirement).exclude(status__in=["received", "closed"]).exists():
        raise ValueError("Bu ihtiyaç için açık satın alma talebi var; tekrar stok ayırmayın.")
    if amount > requirement.shortage or amount > lot.available:
        raise ValueError("Miktar, kalan ihtiyacı veya lotun serbest stok miktarını aşıyor.")
    lot.available -= amount
    lot.save(update_fields=["available"])
    MaterialAllocation.objects.create(requirement=requirement, lot=lot, quantity=amount)


@transaction.atomic
def request_purchase(cid, oid, rid, deadline):
    order = get_object_or_404(Order.objects.select_for_update(), company_id=cid, pk=oid, stage="planning")
    if order.work_orders.filter(cancelled_at=None).exists():
        raise ValueError("Açık iş emri varken rezervasyon değiştirilemez.")
    if not {"purchasing", "planning"}.issubset(active_modules(order.company)):
        raise ValueError("Satın alma veya planlama kapalı.")
    req = get_object_or_404(MaterialRequirement, pk=rid, order=order, material__company_id=cid)
    if deadline > order.due:
        raise ValueError("İhtiyaç tarihi sipariş termininden sonra olamaz.")
    if req.shortage <= 0:
        raise ValueError("Bu ihtiyaç stoktan tamamen karşılanmış.")
    if PurchaseRequest.objects.filter(requirement=req).exists():
        raise ValueError("Bu ihtiyaç zaten satın almaya gönderilmiş.")
    PurchaseRequest.objects.create(requirement=req, company=req.order.company, material=req.material,
                                   quantity=req.shortage, deadline=deadline)


@transaction.atomic
def release_reservation(cid, oid, allocation_id, actor, reason):
    from .models import ReservationRelease, Membership
    from django.core.exceptions import PermissionDenied

    order = get_object_or_404(Order.objects.select_for_update(), company_id=cid, pk=oid, stage="planning")
    if order.work_orders.filter(cancelled_at=None).exists():
        raise ValueError("Açık iş emri varken rezervasyon değiştirilemez.")
    if not actor.is_superuser and not Membership.objects.filter(company_id=cid, user=actor, manager=True).exists():
        raise PermissionDenied
    if not {"stock", "planning"}.issubset(active_modules(order.company)) or order.started:
        raise ValueError("Stok ve planlama açık, üretim başlamamış olmalı.")
    reason = reason.strip()
    if not 1 <= len(reason) <= 250:
        raise ValueError("Geri alma gerekçesi girin (en fazla 250 karakter).")
    allocation = get_object_or_404(MaterialAllocation.objects.select_for_update(),
                                   pk=allocation_id, requirement__order=order,
                                   requirement__material__company_id=cid)
    if hasattr(allocation, "release"):
        raise ValueError("Rezervasyon daha önce geri alındı.")
    if hasattr(allocation, "receipt") or PurchaseRequest.objects.filter(requirement=allocation.requirement).exists():
        raise ValueError("Satın almaya bağlı rezervasyon geri alınamaz.")
    lot = get_object_or_404(MaterialLot.objects.select_for_update(), pk=allocation.lot_id,
                            material_id=allocation.requirement.material_id)
    lot.available += allocation.quantity
    if lot.available > Decimal("9999999999999.999"):
        raise ValueError("Lot miktar sınırı aşılıyor.")
    lot.save(update_fields=["available"])
    ReservationRelease.objects.create(allocation=allocation, actor=actor, reason=reason)
