from datetime import date
from pathlib import Path
from uuid import uuid4
from django.db import transaction, IntegrityError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from . import forms, work_orders
from .order_schema import OrderSchema
from .models import (Product, Material, MaterialLot, RecipeLine, OrderRecipeLine, Order, OrderAttachment,
                     MaterialRequirement, Recipe, Mold, MoldRequirement, PlannedOperation)
from .planning import send_to_planning, reserve, request_purchase, positive, release_reservation


def catalog(request, cid):
    return _catalog(request, cid, "products")


def recipes(request, cid):
    return _catalog(request, cid, "recipes")


def _catalog(request, cid, area):
    ctx = {}
    product_area = area == "products"
    form_types = ({"product": forms.ProductForm} if product_area else {
        "recipe_card": forms.RecipeCardForm, "component": forms.RecipeComponentForm})
    if product_area and "molds" in request.modules:
        form_types["mold"] = forms.MoldForm
    if not product_area and "products" in request.modules:
        form_types["product_recipe"] = forms.ProductRecipeForm
    bound = {}
    if request.method == "POST":
        action = request.POST.get("action")
        if product_area and action == "product_rules":
            from django.core.exceptions import PermissionDenied
            if not request.manager:
                raise PermissionDenied
            product = get_object_or_404(Product, company_id=cid, pk=request.POST.get("product"))
            flags = ["requires_slot", "requires_operations", "requires_mold"]
            for key in flags:
                setattr(product, key, request.POST.get(key) == "on")
            product.save(update_fields=flags)
            request.audit_target = product
            request.audit_completed = True
            request.audit_details = {key: getattr(product, key) for key in flags}
            return redirect("catalog", cid=cid)
        if not product_area and action == "remove_component":
            from django.core.exceptions import PermissionDenied
            if not request.manager:
                raise PermissionDenied
            recipe = get_object_or_404(Recipe, company_id=cid, pk=request.POST.get("recipe"), state="draft")
            component = get_object_or_404(recipe.components, pk=request.POST.get("component"))
            request.audit_details = {"removed_component": component.pk, "quantity": str(component.quantity)}
            component.delete()
            request.audit_target = recipe
            request.audit_completed = True
            return redirect("recipes", cid=cid)
        if not product_area and action == "recipe_state":
            from django.contrib import messages
            from django.core.exceptions import PermissionDenied
            if not request.manager:
                raise PermissionDenied
            recipe = get_object_or_404(Recipe.objects.select_for_update(), pk=request.POST.get("recipe"),
                                       company_id=cid)
            request.audit_target = recipe
            state = request.POST.get("state")
            if state not in ("active", "retired"):
                messages.error(request, "Reçete durumu geçersiz.")
                return redirect("recipes", cid=cid)
            if state == "active" and not recipe.components.exists():
                messages.error(request, "Yürürlüğe almak için reçeteye en az bir bileşen ekleyin.")
            else:
                if state == "active":
                    from .recipe_rules import check_mass
                    try:
                        check_mass(recipe, list(recipe.components.select_related("material")))
                    except ValueError as exc:
                        messages.error(request, str(exc))
                        return redirect("recipes", cid=cid)
                recipe.state = state
                recipe.save(update_fields=["state"])
                messages.success(request, "Reçete durumu güncellendi.")
            return redirect("recipes", cid=cid)
        if action not in form_types:
            raise Http404
        form = form_types[action](request.POST, company=request.company) if action in (
            "recipe_card", "component", "product_recipe") else form_types[action](request.POST)
        if "material" in form.fields:
            form.fields["material"].queryset = Material.objects.filter(company_id=cid)
        if form.is_valid():
            obj = form.save(commit=False)
            if action in ("product", "mold", "recipe_card"):
                obj.company_id = cid
            try:
                with transaction.atomic():
                    obj.save()
                request.audit_target = obj
                request.audit_completed = True
                return redirect("catalog" if product_area else "recipes", cid=cid)
            except IntegrityError:
                form.add_error(None, "Bu kod zaten kullanılıyor. Farklı bir kod girin.")
        bound[action] = form
    for key, cls in form_types.items():
        form = bound.get(key)
        if form is None:
            form = cls(company=request.company) if key in ("recipe_card", "component", "product_recipe") else cls()
        if "material" in form.fields:
            form.fields["material"].queryset = Material.objects.filter(company_id=cid)
        ctx[key + "_form"] = form
    if product_area:
        ctx.update(products=Product.objects.filter(company_id=cid).prefetch_related(
                       "recipe_links__recipe"), molds=Mold.objects.filter(company_id=cid),
                   title="Ürünler")
        return render(request, "products.html", ctx)
    ctx.update(recipes=Recipe.objects.filter(company_id=cid).prefetch_related(
                   "components__material", "product_links__product"), title="Reçeteler")
    return render(request, "recipes.html", ctx)


def planning(request, cid, oid=None, error="", bound=None):
    ctx = {}
    orders = Order.objects.filter(company_id=cid, stage="planning").select_related("product").order_by("due", "pk")
    order = get_object_or_404(orders, pk=oid) if oid else orders.first()
    mold_form = bound if isinstance(bound, forms.MoldRequirementForm) else forms.MoldRequirementForm()
    mold_form.fields["mold"].queryset = Mold.objects.filter(company_id=cid)
    requirements = list(order.requirements.filter(material__company_id=cid).select_related(
        "material", "purchase").prefetch_related("allocations__lot", "allocations__release__actor", "material__lots__delivery__purchase")) if order else []
    for req in requirements:
        req.available_lots = [lot for lot in req.material.lots.all() if lot.available > 0]
    if order:
        ctx["active_job"] = order.work_orders.filter(cancelled_at=None).first()
        if "jobs" in request.modules and not ctx["active_job"]:
            ctx["problems"] = work_orders.readiness(order, requirements)
            ctx["open_operations"] = order.operations.filter(completed=False).count()
            ctx["job_form"] = bound if isinstance(bound, work_orders.IssueForm) else work_orders.IssueForm(
                initial={"center": order.product.work_center, "deadline": order.due})
    ctx.update(summary=OrderSchema(request.company, request.modules).summary(order) if order else [],
               title="Üretim planlama", orders=orders, order=order, error=error, requirements=requirements,
               mold_form=mold_form, operation_form=bound if isinstance(bound, forms.OperationForm) else forms.OperationForm(),
               materials=Material.objects.filter(company_id=cid))
    return render(request, "planning.html", ctx)


@require_POST
def submit(request, cid, oid):
    from .views import workspace
    try:
        changed = send_to_planning(cid, oid, modules=request.modules)
        request.audit_completed = True
        request.audit_details = {"changed": changed}
    except ValueError as exc:
        request.audit_rejected = True
        return workspace(request, cid, oid, str(exc))
    return redirect("plan_order", cid=cid, oid=oid)


@require_POST
def order_details(request, cid, oid):
    from .views import workspace
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(), pk=oid, company_id=cid)
        if order.stage != "draft" or order.started:
            return workspace(request, cid, oid, "Planlamaya gönderilmiş veya başlamış siparişin detayları değiştirilemez.")
        files = request.FILES.getlist("files")
        allowed = {".pdf", ".png", ".jpg", ".jpeg", ".xlsx", ".docx", ".dwg", ".dxf", ".step", ".stp", ".zip"}
        if any(f.size > 20 * 1024 * 1024 or Path(f.name).suffix.lower() not in allowed for f in files):
            return workspace(request, cid, oid, "Dosya başına sınır 20 MB. PDF, resim, Office, CAD ve ZIP dosyaları eklenebilir.")
        form = forms.OrderTechnicalForm(request.POST, instance=order, company=request.company,
                                        modules=request.modules)
        if not form.is_valid():
            request.audit_rejected = True
            return workspace(request, cid, oid, "Teknik bilgi alanlarını kontrol edin.", technical_form=form)
        form.save()
        request.audit_completed = True
        for f in files:
            name = Path(f.name).name
            attachment = OrderAttachment(order=order, name=name)
            attachment.file.save(uuid4().hex + Path(name).suffix.lower(), f, save=True)
    return redirect("order", cid=cid, oid=oid)


def download(request, cid, aid):
    attachment = get_object_or_404(OrderAttachment, pk=aid, order__company_id=cid)
    try:
        return FileResponse(attachment.file.open("rb"), as_attachment=True, filename=attachment.name)
    except FileNotFoundError:
        raise Http404("Dosya bulunamadı.")


@require_POST
def plan_action(request, cid, oid):
    bound = None
    try:
        with transaction.atomic():
            order = get_object_or_404(Order.objects.select_for_update(), company_id=cid, pk=oid, stage="planning")
            action = request.POST.get("action")
            needed = {"issue": "jobs", "reserve": "stock", "release": "stock", "purchase": "purchasing", "mold": "molds"}.get(action)
            if needed and needed not in request.modules:
                raise Http404
            if action == "reserve" and not request.stock_manager:
                from django.core.exceptions import PermissionDenied
                raise PermissionDenied
            if action != "complete_operation" and order.work_orders.filter(cancelled_at=None).exists():
                raise ValueError("Açık iş emri varken plan değiştirilemez.")
            if action == "issue":
                if not {"stock", "jobs"}.issubset(request.modules):
                    raise Http404
                result = work_orders.issue(request, order)
                if isinstance(result, work_orders.IssueForm):
                    return planning(request, cid, oid, bound=result)
                request.audit_target = result
                request.audit_completed = True
                return redirect("work_order", cid=cid, jid=result.pk)
            if action == "reserve":
                reserve(cid, oid, request.POST.get("requirement"), request.POST.get("lot"), request.POST.get("quantity"))
            elif action == "release":
                release_reservation(cid, oid, request.POST.get("allocation"), request.user,
                                    request.POST.get("reason", ""))
            elif action == "purchase":
                request_purchase(cid, oid, request.POST.get("requirement"), date.fromisoformat(request.POST.get("deadline", "")))
            elif action == "requirement":
                material = get_object_or_404(Material, pk=request.POST.get("material"), company_id=cid)
                quantity = positive(request.POST.get("quantity"))
                if material.whole_units and quantity != int(quantity):
                    raise ValueError("Bu malzeme için tam birim girin.")
                if order.requirements.filter(material=material, quantity=quantity).exists():
                    raise ValueError("Aynı malzeme ve miktar zaten ekli.")
                MaterialRequirement.objects.create(order=order, material=material, quantity=quantity)
            elif action in ("mold", "operation"):
                bound = forms.MoldRequirementForm(request.POST) if action == "mold" else forms.OperationForm(request.POST)
                if action == "mold":
                    bound.fields["mold"].queryset = Mold.objects.filter(company_id=cid)
                if not bound.is_valid():
                    return planning(request, cid, oid, bound=bound)
                obj = bound.save(commit=False)
                if obj.deadline > order.due:
                    raise ValueError("Son tarih sipariş termininden sonra olamaz.")
                obj.order = order
                if action == "mold":
                    obj.status = "ready" if obj.mold_id else "requested"
                obj.save()
            elif action == "complete_operation":
                operation = get_object_or_404(PlannedOperation, order=order, pk=request.POST.get("operation"))
                operation.completed = True
                operation.save(update_fields=["completed"])
            else:
                raise ValueError("Geçersiz işlem.")
    except (ValueError, IntegrityError) as exc:
        request.audit_rejected = True
        return planning(request, cid, oid, str(exc) if isinstance(exc, ValueError) else "Kayıt yapılamadı. Alanları kontrol edin.", bound)
    request.audit_completed = True
    return redirect("plan_order", cid=cid, oid=oid)


def moldshop(request, cid, error=""):
    ctx = {}
    ctx.update(title="Kalıphane", error=error,
               requests=MoldRequirement.objects.filter(order__company_id=cid).select_related("order", "mold"))
    return render(request, "moldshop.html", ctx)


@require_POST
def mold_action(request, cid, mid):
    try:
        with transaction.atomic():
            req = get_object_or_404(MoldRequirement.objects.select_for_update(), pk=mid, order__company_id=cid)
            if req.status == "requested":
                code = request.POST.get("code", "").strip()
                if not code or len(code) > 60:
                    raise ValueError("Üretilen kalıp için benzersiz bir kod girin (en fazla 60 karakter).")
                req.mold = Mold.objects.create(company_id=cid, code=code, name=req.description)
                req.status = "ready"
                req.save(update_fields=["mold", "status"])
    except (IntegrityError, ValueError) as exc:
        request.audit_rejected = True
        return moldshop(request, cid, str(exc) if isinstance(exc, ValueError) else "Kalıp kodu zaten kullanılıyor; yeni kalıp için farklı bir kod girin.")
    request.audit_target = req
    request.audit_completed = True
    return redirect("moldshop", cid=cid)
