from django.contrib import messages
from django import forms
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import Order, WorkOrder
from .production import detail_context


class IssueForm(forms.ModelForm):
    class Meta:
        model = WorkOrder
        fields = ["center", "responsible", "deadline"]
        widgets = {"deadline": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}


def readiness(order, requirements):
    problems = []
    if order.started or order.stage != "planning":
        problems.append("Bu sipariş planlama aşamasında değil.")
    if not order.product.is_active:
        problems.append("Ürün pasif. Ürün kartını kontrol edin.")
    if order.product.requires_mold and not order.mold_requirements.exists():
        problems.append("Bu ürün için kalıp ataması zorunlu.")
    if order.product.requires_operations and order.operations.filter(completed=False).exists():
        problems.append("Önce hazırlık operasyonlarını tamamlayın.")
    if not requirements:
        problems.append("Malzeme ihtiyacı tanımlanmamış.")
    for req in requirements:
        if req.material.company_id != order.company_id or any(
            a.lot.material_id != req.material_id for a in req.allocations.all() if not hasattr(a, "release")
        ):
            problems.append("Malzeme ve lot eşleşmesini kontrol edin.")
        elif req.shortage != 0:
            problems.append(f"{req.material.code} için ayrılan miktar ihtiyaçla eşleşmiyor.")
    for item in order.mold_requirements.select_related("mold"):
        if item.status != "ready" or not item.mold_id or item.mold.company_id != order.company_id:
            problems.append("Planlanan kalıp henüz hazır değil.")
            break
    return problems


def issue(request, order):
    # Called inside plan_action with the order locked. Check the live balances again.
    if not request.manager:
        raise PermissionDenied
    requirements = list(order.requirements.select_related("material").prefetch_related(
        "allocations__lot", "allocations__release"))
    problems = readiness(order, requirements)
    if problems:
        raise ValueError(" ".join(problems))
    form = IssueForm(request.POST)
    if not form.is_valid():
        return form
    job = form.save(commit=False)
    if job.deadline > order.due:
        form.add_error("deadline", "Planlanan bitiş sipariş termininden sonra olamaz.")
        return form
    if job.deadline < timezone.localdate():
        messages.warning(request, "İş emrinin bitiş tarihi geçmiş.")
    job.order = order
    job.target = order.quantity
    job.actor = request.user
    job.save()
    return job


@require_GET
def detail(request, cid, jid):
    job = get_object_or_404(WorkOrder.objects.select_related("order__product", "actor", "cancelled_by"),
                            pk=jid, order__company_id=cid, order__product__company_id=cid)
    return render(request, "work_order.html", detail_context(request, job))


@require_POST
@transaction.atomic
def cancel(request, cid, jid):
    if not request.manager:
        raise PermissionDenied
    job = get_object_or_404(WorkOrder, pk=jid, order__company_id=cid)
    order = get_object_or_404(Order.objects.select_for_update(), pk=job.order_id, company_id=cid)
    job.refresh_from_db()
    reason = request.POST.get("reason", "").strip()
    if job.cancelled_at or order.started or order.produced or order.stage != "planning":
        messages.error(request, "İş emri iptal edilemez.")
        return redirect("work_order", cid=cid, jid=jid)
    if not 1 <= len(reason) <= 250:
        messages.error(request, "İptal gerekçesi girin (en fazla 250 karakter).")
        return redirect("work_order", cid=cid, jid=jid)
    job.cancelled_at = timezone.now()
    job.slots.filter(cancelled_at=None).update(cancelled_at=job.cancelled_at, cancelled_by=request.user,
                                               reason=reason)
    job.cancelled_by = request.user
    job.reason = reason
    job.save(update_fields=["cancelled_at", "cancelled_by", "reason"])
    request.audit_target = job
    request.audit_completed = True
    return redirect("work_order", cid=cid, jid=jid)
