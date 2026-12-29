from django import forms
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .models import MaterialUse, Shift
from .operation_lists import columns
from .order_list import export_rows


class ReportFilters(forms.Form):
    start = forms.DateField(label="İlk gün", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(label="Son gün", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    q = forms.CharField(label="Personel, ürün veya sipariş", max_length=100, required=False)
    center = forms.CharField(label="İş merkezi", max_length=100, required=False)
    period = forms.CharField(label="Vardiya", max_length=40, required=False)

    def clean(self):
        data = super().clean()
        if data.get("start") and data.get("end") and data["start"] > data["end"]:
            raise forms.ValidationError("İlk gün son günden sonra olamaz.")
        return data


def values(s, chosen):
    row = dict(day=s.day.strftime("%d.%m.%Y"), job=s.job.number, number=s.job.order.number,
               worker=s.worker, center=s.job.center, period=s.period, minutes=s.minutes,
               quantity=s.quantity, approved=s.approved, shipped=s.shipped, ready=s.ready,
               pending=s.pending, rejected=s.rejected, net_quantity=s.quantity - s.rejected, product=s.job.order.product.name, actor=s.actor.username)
    return [row[c["key"]] for c in chosen]


@require_GET
def register(request, cid):
    filters = ReportFilters(request.GET)
    _, chosen, personal = columns(request, "shifts")
    qs = Shift.objects.filter(job__order__company_id=cid, job__order__product__company_id=cid)
    if filters.is_valid():
        data = filters.cleaned_data
        if data["start"]:
            qs = qs.filter(day__gte=data["start"])
        if data["end"]:
            qs = qs.filter(day__lte=data["end"])
        if data["center"]:
            qs = qs.filter(job__center__icontains=data["center"])
        if data["period"]:
            qs = qs.filter(period__icontains=data["period"])
        if q := data["q"]:
            qs = qs.filter(Q(worker__icontains=q) | Q(job__order__number__icontains=q) |
                           Q(job__order__product__name__icontains=q))
    else:
        qs = qs.none()
    qs = qs.select_related("job__order__product", "actor").order_by("-day", "-pk")
    if filters.is_valid() and request.GET.get("export") == "csv":
        return export_rows("vardiyalar", chosen, (values(s, chosen) for s in qs.iterator()))
    totals = qs.aggregate(**{key + "_total": Sum(key, default=0)
                             for key in ("quantity", "minutes", "approved", "shipped", "rejected")})
    totals["net_quantity"] = totals["quantity_total"] - totals["rejected_total"]
    materials = []
    if "stock" in request.modules:
        materials = MaterialUse.objects.filter(
            shift__in=qs, lot__material__company_id=cid
        ).values("lot__material__code", "lot__material__name", "lot__material__unit").annotate(
            net=Sum("quantity", filter=Q(scrap=False), default=0),
            loss=Sum("quantity", filter=Q(scrap=True), default=0),
            total=Sum("quantity")
        ).order_by("lot__material__code")
    page = Paginator(qs, 30).get_page(request.GET.get("page"))
    return render(request, "shifts.html", dict(
        title="Vardiya raporu", filters=filters, columns=chosen, personal=personal,
        rows=[(s.job_id, s.pk, values(s, chosen)) for s in page], page=page,
        materials=materials, **totals))
