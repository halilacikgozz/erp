"""Sales field definitions. Only stable keys are used for storage and queries."""
from datetime import date
from decimal import Decimal

from django import forms
from django.utils.formats import localize
from django.utils.functional import cached_property

from .models import ScreenRevision
from .modules import active_modules

SCREEN = "orders"
CORE = ("number", "customer", "product", "quantity", "due")
TECHNICAL = ("product_size", "product_type", "mold_numbers", "volume_per_piece",
             "serial_start", "lot_number", "responsible_person")
CALCULATED = ("status", "produced", "approved", "shipped", "remaining", "total_volume")
LABELS = {
    "number": "Sipariş no", "customer": "Müşteri", "product": "Ürün", "quantity": "Adet",
    "due": "Teslim tarihi", "status": "Durum", "product_size": "Boyut / ebat",
    "product_type": "Ürün tipi", "mold_numbers": "Kalıp numaraları",
    "volume_per_piece": "Hacim (dm³/adet)", "total_volume": "Toplam hacim (dm³)",
    "serial_start": "Seri sıra başlangıcı", "lot_number": "Lot numarası",
    "responsible_person": "Sorumlu personel", "details": "Müşteri talepleri ve notlar",
    "produced": "Üretilen", "approved": "Onaylanan", "shipped": "Sevk edilen",
    "remaining": "Sevk bekleyen",
}
KINDS = {"text": "Metin", "decimal": "Ondalık sayı", "integer": "Tam sayı",
         "date": "Tarih", "choice": "Seçim listesi", "boolean": "Evet / Hayır"}


def defaults():
    return [dict(key=key, label=label, kind="standard", required=key in CORE,
                 entry=key not in CALCULATED, listed=key in CORE + ("status", "product_size"))
            for key, label in LABELS.items()]


def custom_field(column):
    kind = column["kind"]
    args = {"label": column["label"], "required": column["required"]}
    if kind == "decimal":
        return forms.DecimalField(max_digits=18, decimal_places=4, localize=True, **args)
    if kind == "integer":
        return forms.IntegerField(min_value=-10**14, max_value=10**14, **args)
    if kind == "date":
        return forms.DateField(widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}), **args)
    if kind in ("choice", "boolean"):
        options = column["options"] if kind == "choice" else ["Evet", "Hayır"]
        return forms.ChoiceField(choices=[("", "Seçin")] + [(v, v) for v in options], **args)
    return forms.CharField(max_length=500, **args)


def display(order, column):
    key = column["key"]
    if key == "status":
        if not order.remaining:
            return "Tamamlandı"
        if order.started:
            return "İşlemde"
        return order.get_stage_display()
    if key in LABELS:
        value = getattr(order, key)
    else:
        value = order.custom_values.get(key)
        if value not in (None, ""):
            if column["kind"] == "date":
                value = date.fromisoformat(value)
            elif column["kind"] == "decimal":
                value = Decimal(value)
    if value in (None, ""):
        return "—"
    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")
    return localize(value)


class OrderSchema:
    def __init__(self, company, modules=None):
        self.company = company
        self.modules = modules
        self.revision = ScreenRevision.objects.filter(company=company, screen=SCREEN).order_by("-pk").first()
        self.version = self.revision.pk if self.revision else 0
        self.columns = self.revision.columns if self.revision else defaults()

    @cached_property
    def active(self):
        modules = self.modules if self.modules is not None else active_modules(self.company)
        hidden = set()
        if "technical" not in modules:
            hidden.update((*TECHNICAL, "total_volume"))
        if "jobs" not in modules:
            hidden.update(("produced", "approved"))
        return {c["key"]: c for c in self.columns if c["key"] not in hidden}

    def summary(self, order):
        rows = []
        for key, col in self.active.items():
            if col["entry"] and key not in CORE:
                rows.append((col["label"], display(order, col)))
                if key == "volume_per_piece":
                    rows.append((self.active["total_volume"]["label"], localize(order.total_volume)
                                 if order.total_volume is not None else "—"))
        return rows

    def missing(self, order):
        return [c["label"] for k, c in self.active.items()
                if c["entry"] and c["required"] and k not in CORE
                and (getattr(order, k) if k in LABELS else order.custom_values.get(k)) in (None, "")]
