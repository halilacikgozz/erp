from decimal import Decimal, InvalidOperation

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from .models import Material, Order, OrderRecipeLine, ProductRecipe, Recipe, RecipeComponent


class OrderRecipeForm(forms.Form):
    material = forms.ModelChoiceField(queryset=Material.objects.none())
    quantity = forms.DecimalField(max_digits=12, decimal_places=3, min_value=Decimal("0.001"))

    def __init__(self, company, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["material"].queryset = Material.objects.filter(company=company).order_by("code")


@require_POST
@transaction.atomic
def update(request, cid, oid):
    if not request.manager:
        raise PermissionDenied
    order = get_object_or_404(Order.objects.select_for_update(), pk=oid, company_id=cid, product__company_id=cid)
    if order.stage != "draft" or order.started or order.work_orders.filter(cancelled_at=None).exists():
        messages.error(request, "Özel reçete yalnız satış aşamasındaki siparişte düzenlenebilir.")
        return redirect("order", cid=cid, oid=oid)
    action = request.POST.get("action")
    if action == "use_product":
        order.recipe_lines.all().delete()
        default = ProductRecipe.objects.filter(product=order.product, is_default=True,
                                               recipe__company_id=cid, recipe__state="active").select_related("recipe").first()
        order.selected_recipe = default.recipe if default else None
        order.save(update_fields=["selected_recipe"])
        messages.success(request, "Sipariş ürünün varsayılan reçetesini kullanacak.")
        return redirect("order", cid=cid, oid=oid)
    if action == "select_recipe":
        recipe = get_object_or_404(Recipe.objects.filter(
            company_id=cid, state="active", product_links__product=order.product), pk=request.POST.get("recipe"))
        order.recipe_lines.all().delete()
        order.selected_recipe = recipe
        order.save(update_fields=["selected_recipe"])
        messages.success(request, "Sipariş reçetesi seçildi.")
        return redirect("order", cid=cid, oid=oid)
    materials = request.POST.getlist("material")
    quantities = request.POST.getlist("quantity")
    rows_input = [(m, q) for m, q in zip(materials, quantities) if m or q]
    if action != "save" or len(materials) != len(quantities) or not rows_input or len(rows_input) > 30:
        messages.error(request, "Özel reçeteye 1–30 malzeme satırı girin.")
        return redirect("order", cid=cid, oid=oid)
    rows = []
    seen = set()
    for material_id, raw_quantity in rows_input:
        form = OrderRecipeForm(request.company, {"material": material_id, "quantity": raw_quantity})
        if not form.is_valid():
            messages.error(request, "Malzeme ve miktar alanlarını kontrol edin.")
            return redirect("order", cid=cid, oid=oid)
        material = form.cleaned_data["material"]
        if material.pk in seen:
            messages.error(request, "Aynı malzeme reçetede iki kez bulunamaz.")
            return redirect("order", cid=cid, oid=oid)
        seen.add(material.pk)
        rows.append(OrderRecipeLine(order=order, material=material, quantity=form.cleaned_data["quantity"]))
    try:
        code = f"ORD-{order.pk:06d}"
        version = (Recipe.objects.filter(company_id=cid, code=code).order_by("-version")
                   .values_list("version", flat=True).first() or 0) + 1
        recipe = Recipe.objects.create(company_id=cid, code=code,
            name=f"{order.number} · Sipariş özel reçetesi", kind="bom", version=version,
            state="active", output_quantity=1, output_unit=order.product.unit,
            description="Sipariş için özel reçete revizyonu.")
        RecipeComponent.objects.bulk_create([
            RecipeComponent(recipe=recipe, material=row.material, quantity=row.quantity)
            for row in rows
        ])
        order.recipe_lines.all().delete()
        OrderRecipeLine.objects.bulk_create(rows)
        order.selected_recipe = recipe
        order.save(update_fields=["selected_recipe"])
    except IntegrityError:
        messages.error(request, "Sipariş reçetesi kaydedilemedi.")
    else:
        messages.success(request, "Siparişe özel reçete kaydedildi.")
    return redirect("order", cid=cid, oid=oid)
