from datetime import date
from pathlib import Path
from uuid import uuid4
from django.db import transaction, IntegrityError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from . import forms
from .models import (Company, Product, Material, MaterialLot, RecipeLine, Order, OrderAttachment,
                     MaterialRequirement, PurchaseRequest, Mold, MoldRequirement, PlannedOperation)
from .planning import send_to_planning, reserve, request_purchase, positive


def context(cid):
    return {"company": get_object_or_404(Company, pk=cid), "companies": Company.objects.all()}


def catalog(request, cid):
    ctx = context(cid)
    form_types = {"product": forms.ProductForm, "material": forms.MaterialForm,
                  "lot": forms.MaterialLotForm, "recipe": forms.RecipeForm, "mold": forms.MoldForm}
    bound = {}
    if request.method == "POST":
        action = request.POST.get("action")
        if action not in form_types:
            raise Http404
        form = form_types[action](request.POST)
        if "product" in form.fields:
            form.fields["product"].queryset = Product.objects.filter(company_id=cid)
        if "material" in form.fields:
            form.fields["material"].queryset = Material.objects.filter(company_id=cid)
        if form.is_valid():
            obj = form.save(commit=False)
            if action in ("product", "material", "mold"):
                obj.company_id = cid
            try:
                with transaction.atomic():
                    obj.save()
                return redirect("catalog", cid=cid)
            except IntegrityError:
                form.add_error(None, "Bu kod zaten kullanılıyor. Farklı bir kod girin.")
        bound[action] = form
    for key, cls in form_types.items():
        form = bound.get(key, cls())
        if "product" in form.fields:
            form.fields["product"].queryset = Product.objects.filter(company_id=cid)
        if "material" in form.fields:
            form.fields["material"].queryset = Material.objects.filter(company_id=cid)
        ctx[key + "_form"] = form
    ctx.update(products=Product.objects.filter(company_id=cid).prefetch_related("recipe_lines__material"),
               materials=Material.objects.filter(company_id=cid).prefetch_related("lots"),
               molds=Mold.objects.filter(company_id=cid), title="Ürün, reçete ve kaynaklar")
    return render(request, "catalog.html", ctx)


def planning(request, cid, oid=None, error="", bound=None):
    ctx = context(cid)
    get_object_or_404(Company, pk=cid, manufacturing=True)
    orders = Order.objects.filter(company_id=cid, stage="planning").select_related("product").order_by("due", "pk")
    order = get_object_or_404(orders, pk=oid) if oid else orders.first()
    mold_form = bound if isinstance(bound, forms.MoldRequirementForm) else forms.MoldRequirementForm()
    mold_form.fields["mold"].queryset = Mold.objects.filter(company_id=cid)
    requirements = list(order.requirements.select_related("material").prefetch_related("allocations__lot")) if order else []
    for req in requirements:
        req.available_lots = req.material.lots.filter(available__gt=0)
    ctx.update(title="Üretim planlama", orders=orders, order=order, error=error, requirements=requirements,
               mold_form=mold_form, operation_form=bound if isinstance(bound, forms.OperationForm) else forms.OperationForm(),
               materials=Material.objects.filter(company_id=cid))
    return render(request, "planning.html", ctx)


@require_POST
def submit(request, cid, oid):
    from .views import workspace
    try:
        send_to_planning(cid, oid)
    except ValueError as exc:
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
        form = forms.OrderTechnicalForm(request.POST, instance=order)
        if not form.is_valid():
            return workspace(request, cid, oid, "Teknik bilgi alanlarını kontrol edin.", technical_form=form)
        form.save()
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
            if action == "reserve":
                reserve(cid, oid, request.POST.get("requirement"), request.POST.get("lot"), request.POST.get("quantity"))
            elif action == "purchase":
                request_purchase(cid, oid, request.POST.get("requirement"), date.fromisoformat(request.POST.get("deadline", "")))
            elif action == "requirement":
                material = get_object_or_404(Material, pk=request.POST.get("material"), company_id=cid)
                MaterialRequirement.objects.create(order=order, material=material, quantity=positive(request.POST.get("quantity")))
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
        return planning(request, cid, oid, str(exc) if isinstance(exc, ValueError) else "Kayıt yapılamadı. Alanları kontrol edin.", bound)
    return redirect("plan_order", cid=cid, oid=oid)


def purchasing(request, cid, error=""):
    ctx = context(cid)
    ctx.update(title="Satın alma", error=error,
               requests=PurchaseRequest.objects.filter(requirement__order__company_id=cid).select_related("requirement__order", "requirement__material"),
               external=PlannedOperation.objects.filter(order__company_id=cid, kind="external").select_related("order"))
    return render(request, "purchasing.html", ctx)


@require_POST
def purchase_action(request, cid, pid):
    with transaction.atomic():
        purchase = get_object_or_404(PurchaseRequest.objects.select_for_update(), pk=pid, requirement__order__company_id=cid)
        supplier = request.POST.get("supplier", "").strip()
        if not supplier or len(supplier) > 150:
            return purchasing(request, cid, "Tedarikçi adı girin (en fazla 150 karakter).")
        if purchase.status == "requested":
            purchase.supplier = supplier
            purchase.status = "ordered"
            purchase.save(update_fields=["supplier", "status"])
    return redirect("purchasing", cid=cid)


def moldshop(request, cid, error=""):
    ctx = context(cid)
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
        return moldshop(request, cid, str(exc) if isinstance(exc, ValueError) else "Kalıp kodu zaten kullanılıyor; yeni kalıp için farklı bir kod girin.")
    return redirect("moldshop", cid=cid)
