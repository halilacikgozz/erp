from uuid import uuid4
from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from .models import Order, ProductionCorrection, Shift, ShiftEvent, WorkOrder
from .production import locked_job


class CorrectionForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, max_value=1000000)
    reason = forms.CharField(max_length=250, min_length=3)
    token = forms.UUIDField(initial=uuid4)


@require_POST
def reject(request, cid, jid, sid):
    if not request.final_inspector:
        raise PermissionDenied
    return correct(request, cid, jid, sid, "reject")


@require_POST
def reverse_shipment(request, cid, jid, sid):
    if not request.dispatcher:
        raise PermissionDenied
    return correct(request, cid, jid, sid, "reverse")


def correct(request, cid, jid, sid, kind):
    try:
        with transaction.atomic():
            job = locked_job(cid, jid)
            shift = get_object_or_404(Shift.objects.select_for_update(), pk=sid, job=job)
            form = CorrectionForm(request.POST)
            if not form.is_valid():
                raise ValueError("Miktar ve en az üç karakterlik gerekçe girin.")
            data = form.cleaned_data
            if ProductionCorrection.objects.filter(token=data["token"]).exists():
                raise ValueError("Bu düzeltme daha önce kaydedildi.")
            pending = kind == "reject" and request.POST.get("source") == "pending"
            if kind == "reject":
                limit = shift.pending if pending else shift.ready
                if data["quantity"] > limit:
                    raise ValueError(f"Bu grupta en fazla {limit} adet reddedilebilir.")
                event = None
                if not pending:
                    shift.approved -= data["quantity"]
                    job.order.approved -= data["quantity"]
                shift.rejected += data["quantity"]
                shift.rejected_before += data["quantity"]
                job.order.produced -= data["quantity"]
                shift.save(update_fields=["approved", "rejected", "rejected_before"])
                job.order.save(update_fields=["approved", "produced"])
            else:
                event = get_object_or_404(ShiftEvent.objects.select_for_update(),
                                          pk=request.POST.get("event"), shift=shift, kind="ship")
                if data["quantity"] > min(event.net_quantity, shift.shipped, job.order.shipped):
                    raise ValueError("Sevk iptali miktarı kayıtlı sevki aşıyor.")
                shift.shipped -= data["quantity"]
                job.order.shipped -= data["quantity"]
                shift.save(update_fields=["shipped"])
                job.order.save(update_fields=["shipped"])
            ProductionCorrection.objects.create(job=job, shift=shift, from_pending=pending, kind=kind, token=data["token"],
                quantity=data["quantity"], reason=data["reason"].strip(), actor=request.user, shift_event=event)
    except IntegrityError:
        messages.error(request, "Düzeltme çakıştı. Son kayıtları yenileyip kontrol edin.")
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        request.audit_target = shift
        request.audit_completed = True
        request.audit_details = {"quantity": data["quantity"], "reason": data["reason"].strip(), "kind": kind}
        messages.success(request, "Düzeltme gerekçesiyle kaydedildi.")
    return redirect("work_order", cid=cid, jid=jid)
