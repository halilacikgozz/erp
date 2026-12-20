import csv

from django import forms
from django.core.paginator import Paginator
from django.db.models import Case, DecimalField, F, Q, When
from django.db.models.fields.json import KeyTextTransform
from django.db.models.functions import Cast
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.timezone import localdate
from django.views.decorators.http import require_GET

from .column_views import visible_columns
from .models import Order
from .order_schema import OrderSchema, display


class Filters(forms.Form):
    q = forms.CharField(label="Ara", required=False, max_length=100)
    state = forms.ChoiceField(label="Durum", required=False, choices=[
        ("", "Tümü"), ("open", "Açık"), ("late", "Geciken"),
        ("planning", "Planlamada"), ("done", "Tamamlanan")])
    start = forms.DateField(label="İlk teslim tarihi", required=False,
                            widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(label="Son teslim tarihi", required=False,
                          widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        data = super().clean()
        if data.get("start") and data.get("end") and data["start"] > data["end"]:
            raise forms.ValidationError("Tarih aralığını kontrol edin.")
        return data


def sort_field(col):
    key = col["key"]
    if col["kind"] != "standard":
        value = KeyTextTransform(key, "custom_values")
        if col["kind"] in ("integer", "decimal"):
            return Cast(value, DecimalField(max_digits=20, decimal_places=4))
        return value
    return {
        "status": Case(When(quantity=F("shipped"), then=3), When(started=True, then=2),
                       When(stage="planning", then=1), default=0),
        "product": F("product__name"), "remaining": F("quantity") - F("shipped"),
        "total_volume": F("volume_per_piece") * F("quantity"),
    }.get(key, F(key))


def safe_cell(value):
    value = str(value)
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")) else value


@require_GET
def orders(request, cid):
    _, columns, personal = visible_columns(request, OrderSchema(request.company, request.modules))
    qs = Order.objects.filter(company=request.company).select_related("product")
    filters = Filters(request.GET)
    if filters.is_valid():
        data = filters.cleaned_data
        if term := data["q"]:
            query = Q(number__icontains=term) | Q(customer__icontains=term) | Q(product__name__icontains=term)
            for col in columns:
                key = col["key"]
                if col["kind"] != "standard":
                    query |= Q(**{f"custom_values__{key}__icontains": term})
                elif key in ("product_size", "product_type", "mold_numbers", "lot_number", "responsible_person", "details"):
                    query |= Q(**{key + "__icontains": term})
            qs = qs.filter(query)
        pending = Q(quantity__gt=F("shipped"))
        qs = qs.filter({"open": pending, "late": pending & Q(due__lt=localdate()),
                        "planning": pending & Q(stage="planning"), "done": ~pending}.get(data["state"], Q()))
        if data["start"]:
            qs = qs.filter(due__gte=data["start"])
        if data["end"]:
            qs = qs.filter(due__lte=data["end"])
    else:
        qs = qs.none()
    sort = request.GET.get("sort", "")
    col = next((c for c in columns if c["key"] == sort.removeprefix("-")), None)
    if col:
        expr = sort_field(col)
        qs = qs.order_by(expr.desc(nulls_last=True) if sort.startswith("-") else expr.asc(nulls_last=True), "pk")
    else:
        qs = qs.order_by("due", "pk")
    if request.GET.get("export") == "csv" and filters.is_valid():
        return export_rows("siparisler", columns, ([display(o, c) for c in columns] for o in qs.iterator()))
    page = Paginator(qs, 30).get_page(request.GET.get("page"))
    rows = [(order.pk, [display(order, c) for c in columns]) for order in page]
    return render(request, "orders.html", dict(title="Siparişler", columns=columns, personal=personal,
                                               rows=rows, page=page, filters=filters, sort=sort))


def export_rows(filename, columns, rows):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")
    writer.writerow(safe_cell(c["label"]) for c in columns)
    for row in rows:
        writer.writerow(safe_cell(value) for value in row)
    return response
