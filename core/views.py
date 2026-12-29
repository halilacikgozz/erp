from django.contrib import messages
from uuid import UUID, uuid4
from django.http import Http404
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_http_methods
from .forms import OrderCreateForm, OrderTechnicalForm
from .models import Entry, Lot, Order
from .workflow import transition


def workspace(request, cid, oid, error="", technical_form=None):
    company = request.company
    orders = Order.objects.filter(company=company).select_related("company", "product__stock").order_by("-pk")
    order = get_object_or_404(orders, pk=oid)
    if technical_form is None:
        technical_form = OrderTechnicalForm(instance=order, company=company, modules=request.modules)
    return render(request, "workspace.html", {"company": company,
        "order": order, "summary": technical_form.schema.summary(order), "error": error, "token": uuid4(),
        "technical_form": technical_form})


@require_http_methods(["GET", "POST"])
def create(request, cid):
    company = request.company
    form = OrderCreateForm(request.POST if request.method == "POST" else None, company=company,
                           modules=request.modules)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                order = form.save()
            request.audit_target = order
            request.audit_completed = True
            messages.success(request, f"#{order.number} siparişi oluşturuldu.")
            return redirect("order", cid=cid, oid=order.pk)
        except IntegrityError:
            form.add_error("number", "Bu sipariş numarası firmada zaten kullanılıyor.")
    return render(request, "order_create.html", {
        "title": "Yeni sipariş", "company": company, "form": form})


@require_POST
def change(request, cid, oid):
    if request.company.manufacturing and "jobs" not in request.modules:
        raise Http404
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
