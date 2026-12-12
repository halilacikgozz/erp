from uuid import UUID, uuid4
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_http_methods
from .forms import OrderCreateForm, OrderTechnicalForm
from .models import Company, Entry, Lot, Order, Product, MaterialLot
from .workflow import transition


def index(request):
    return redirect("workspace", cid=Company.objects.earliest("pk").pk)


def workspace(request, cid, oid=None, error="", technical_form=None):
    company = get_object_or_404(Company, pk=cid)
    orders = Order.objects.filter(company=company).select_related("company", "product__stock").order_by("-pk")
    order = get_object_or_404(orders, pk=oid) if oid else orders.first()
    return render(request, "workspace.html", {"company": company, "companies": Company.objects.all(),
        "orders": orders, "order": order, "products": company.product_set.all(), "error": error, "token": uuid4(),
        "technical_form": technical_form if technical_form is not None else OrderTechnicalForm(instance=order)})


@require_http_methods(["GET", "POST"])
def create(request, cid):
    company = get_object_or_404(Company, pk=cid)
    form = OrderCreateForm(request.POST if request.method == "POST" else None, company=company)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                order = form.save()
            return redirect("order", cid=cid, oid=order.pk)
        except IntegrityError:
            form.add_error("number", "Bu sipariş numarası firmada zaten kullanılıyor.")
    return render(request, "order_create.html", {
        "title": "Yeni sipariş", "company": company, "companies": Company.objects.all(), "form": form})


@require_POST
def change(request, cid, oid):
    try:
        with transaction.atomic():
            order = get_object_or_404(Order.objects.select_for_update(), pk=oid, company_id=cid)
            if order.stage == "planning" or not order.product.stock_id:
                raise ValueError("Bu sipariş yeni üretim planlama akışındadır. Üretim bildirimi bu aşamada açık değil.")
            token = UUID(request.POST["token"])
            if not Entry.objects.filter(order=order, token=token).exists():
                lot = get_object_or_404(Lot.objects.select_for_update(), pk=order.product.stock_id, company_id=cid)
                qty = int(request.POST.get("qty", "1"))
                action = request.POST["action"]
                label = transition(order, lot, action, qty, int(request.POST.get("consumed") or 0),
                                   int(request.POST.get("scrap") or 0))
                order.save()
                lot.save(update_fields=["available"])
                Entry.objects.create(order=order, token=token, label=label, amount=order.needed if action=="start" else qty)
    except (ValueError, KeyError, IntegrityError) as exc:
        return workspace(request, cid, oid, str(exc) if isinstance(exc, ValueError) else "İşlem kaydedilemedi.")
    return redirect("order", cid=cid, oid=oid)


def stock(request, cid):
    company = get_object_or_404(Company, pk=cid)
    return render(request, "module.html", {
        "title": "Stok", "company": company, "companies": Company.objects.all(),
        "lots": company.lot_set.order_by("item", "code"),
        "material_lots": MaterialLot.objects.filter(material__company=company).select_related("material"),
    })


def jobs(request, cid):
    company = get_object_or_404(Company, pk=cid, manufacturing=True)
    return render(request, "module.html", {
        "title": "İş emirleri", "company": company, "companies": Company.objects.all(),
        "production": True,
        "orders": company.order_set.select_related("product").order_by("due", "pk"),
    })
