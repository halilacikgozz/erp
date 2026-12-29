from django.core.paginator import Paginator
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from .column_views import edit_selection, selection
from . import forms
from .models import Material, MaterialLot, WorkOrder

TITLES = {"shifts": "Vardiya raporu", "purchasing": "Satın alma", "stock": "Planlama stokları", "jobs": "İş emirleri"}
FIELDS = {
    "shifts": {"day": "Tarih", "job": "İş emri", "number": "Sipariş", "period": "Vardiya",
               "worker": "Personel", "center": "İş merkezi", "minutes": "Dakika", "quantity": "Brüt üretim", "rejected": "Ret", "net_quantity": "Net üretim",
               "approved": "Onaylanan", "shipped": "Sevk edilen", "pending": "Kalite bekleyen",
               "ready": "Sevke hazır", "product": "Ürün", "actor": "Kaydeden"},
    "purchasing": {"number": "Sipariş", "material": "Malzeme", "quantity": "Talep", "unit": "Birim",
                   "deadline": "İhtiyaç tarihi", "supplier": "Tedarikçi", "status": "Durum",
                   "remaining": "Teslim bekleyen", "pending": "Kontrolde", "accepted": "Kabul",
                   "rejected": "Ret", "code": "Malzeme kodu"},
    "stock": {"material": "Malzeme", "lot": "Lot", "available": "Serbest stok / birim",
              "code": "Malzeme kodu", "kind": "Tür"},
    "jobs": {"number": "Sipariş", "product": "Ürün", "center": "İş merkezi", "status": "Durum",
             "progress": "Üretilen / Plan", "due": "Teslim tarihi", "pending": "Kalite bekleyen",
             "approved": "Onaylanan", "to_make": "Üretilecek"},
}
DEFAULTS = {"shifts": ("day", "job", "number", "period", "worker", "center",
                        "minutes", "quantity", "rejected", "net_quantity", "approved", "shipped"),
            "purchasing": ("number", "material", "quantity", "unit", "deadline", "supplier",
                            "status", "remaining", "pending"),
            "stock": ("material", "lot", "available"),
            "jobs": ("number", "product", "center", "status", "progress")}


def columns(request, screen):
    options = {k: dict(key=k, label=label, listed=k in DEFAULTS[screen])
               for k, label in FIELDS[screen].items()}
    return selection(request, screen, options)


def preferences(screen):
    @require_http_methods(["GET", "POST"])
    def edit(request, cid):
        options, chosen, _ = columns(request, screen)
        return edit_selection(request, screen, options, chosen, screen, TITLES[screen])
    return edit


def table(request, screen, queryset, values, **extra):
    _, chosen, personal = columns(request, screen)
    page = Paginator(queryset, 30).get_page(request.GET.get("page"))
    rows = []
    for item in page:
        fields = values(item)
        rows.append((item.pk, [fields[c["key"]] for c in chosen]))
    return render(request, "module.html", dict(
        title="Stok" if screen == "stock" else TITLES[screen], caption=TITLES[screen],
        columns=chosen, personal=personal, page=page, rows=rows, production=screen == "jobs",
        settings_route=screen + "_personal", **extra))


def lot_values(lot):
    return dict(material=lot.material.name, lot=f"{lot.code} · #{lot.pk}", code=lot.material.code,
                kind=lot.material.get_kind_display(),
                available=f"{lot.available} {lot.material.get_unit_display()}")


def job_values(order):
    status = "İş emri bekliyor"
    if order.active_jobs:
        status = order.active_jobs[0].number + " · " + order.active_jobs[0].status
    elif order.started:
        status = "Üretimde" if order.to_make else "Üretim tamamlandı"
    return dict(number="#" + order.number, product=order.product.name,
                center=order.active_jobs[0].center if order.active_jobs else order.product.work_center or "—", status=status,
                progress=f"{order.produced} / {order.quantity}", due=order.due,
                pending=order.pending, approved=order.approved, to_make=order.to_make)


@require_http_methods(["GET", "POST"])
def stock(request, cid):
    if request.method == "POST" and not request.stock_manager:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    material_form = forms.MaterialForm()
    lot_form = forms.MaterialLotForm()
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "rules":
            from django.shortcuts import get_object_or_404
            mat = get_object_or_404(Material, company_id=cid, pk=request.POST.get("material"))
            mat.whole_units = request.POST.get("whole_units") == "on"
            mat.lab_required = request.POST.get("lab_required") == "on"
            mat.save(update_fields=["whole_units", "lab_required"])
            request.audit_completed = True
            request.audit_target = mat
            request.audit_details = {"whole_units": mat.whole_units, "lab_required": mat.lab_required}
            return redirect("stock", cid=cid)
        if action not in ("material", "lot"):
            return redirect("stock", cid=cid)
        form = forms.MaterialForm(request.POST) if action == "material" else forms.MaterialLotForm(request.POST)
        if action == "material":
            material_form = form
        else:
            lot_form = form
        if "material" in form.fields:
            form.fields["material"].queryset = Material.objects.filter(company_id=cid)
        if form.is_valid():
            item = form.save(commit=False)
            if action == "material":
                item.company_id = cid
            try:
                with transaction.atomic():
                    item.save()
            except IntegrityError:
                messages.error(request, "Bu malzeme kodu firmada zaten kullanılıyor.")
            else:
                messages.success(request, "Malzeme kartı kaydedildi." if action == "material" else "Lot stoğu kaydedildi.")
                request.audit_target = item
                request.audit_completed = True
                return redirect("stock", cid=cid)
        else:
            messages.error(request, "Malzeme veya lot alanlarını kontrol edin.")
    lots = MaterialLot.objects.filter(material__company=request.company).select_related("material")
    return table(request, "stock", lots.order_by("material__name", "code", "pk"), lot_values,
                 lots=request.company.lot_set.order_by("item", "code"),
                 materials=Material.objects.filter(company_id=cid), material_form=material_form, lot_form=lot_form)


@require_GET
def jobs(request, cid):
    orders = request.company.order_set.select_related("product").order_by("due", "pk")
    from django.db.models import Prefetch
    orders = orders.prefetch_related(Prefetch("work_orders", queryset=WorkOrder.objects.filter(
        cancelled_at=None), to_attr="active_jobs"))
    jobs = WorkOrder.objects.filter(order__company=request.company).select_related("order").order_by("-pk")
    return table(request, "jobs", orders, job_values,
                 issued=Paginator(jobs, 20).get_page(request.GET.get("issued")))
