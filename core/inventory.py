"""Read-only comparisons. A common lot code does not establish physical identity."""
from django.core.paginator import Paginator
from django.db.models import OuterRef, Subquery, DecimalField, Value
from django.db.models.functions import Coalesce
from django.db.models import Exists, F, Q, Sum
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .models import MaterialUse, MixInput, Lot, MaterialAllocation, MaterialLot
from .order_list import export_rows


def planning_lots(cid):
    lots = MaterialLot.objects.filter(material__company_id=cid)
    active = Q(materialallocation__release__isnull=True,
               materialallocation__requirement__order__company_id=cid,
               materialallocation__requirement__material_id=F("material_id"))
    def used_by(rows):
        amounts = rows.filter(lot=OuterRef("pk")).values("lot").annotate(q=Sum("quantity")).values("q")
        return Coalesce(Subquery(amounts), Value(0), output_field=DecimalField(max_digits=18, decimal_places=3))

    return lots.select_related("material").annotate(
        mixed=used_by(MixInput.objects.all()), scrap=used_by(MaterialUse.objects.filter(scrap=True)),
        held=Sum(F("materialallocation__quantity") - F("materialallocation__consumed"),
                 filter=active, default=0),
        used=Sum("materialallocation__consumed", filter=active, default=0),
        repeated=Exists(lots.filter(code__iexact=OuterRef("code"), material_id=OuterRef("material_id"))
                        .exclude(pk=OuterRef("pk"))),
        overlap=Exists(Lot.objects.filter(company_id=cid, code__iexact=OuterRef("code"))),
    ).order_by("material__name", "code", "pk")


def legacy_lots(cid):
    return Lot.objects.filter(company_id=cid).annotate(
        held=Sum("product__order__reserved", filter=Q(product__company_id=cid, product__order__company_id=cid),
                 default=0),
        overlap=Exists(MaterialLot.objects.filter(material__company_id=cid, code__iexact=OuterRef("code"))),
    ).order_by("item", "code", "pk")


def record(lot, legacy=False):
    warnings = []
    if lot.overlap:
        warnings.append("İki listede aynı lot kodu")
    if not legacy and lot.repeated:
        warnings.append("Aynı malzemede tekrarlanan lot kodu")
    return ["Eski" if legacy else "Planlama", lot.pk, lot.item if legacy else str(lot.material),
            lot.code, "Belirtilmemiş" if legacy else lot.material.get_unit_display(),
            lot.available, lot.held, lot.available + lot.held, "—" if legacy else lot.used,
            "—" if legacy else lot.mixed, "—" if legacy else lot.scrap, " · ".join(warnings) or "—"]


@require_GET
def audit(request, cid):
    current, legacy = planning_lots(cid), legacy_lots(cid)
    term = request.GET.get("q", "").strip()[:100]
    if term:
        current = current.filter(Q(code__icontains=term) | Q(material__name__icontains=term) |
                                 Q(material__code__icontains=term))
        legacy = legacy.filter(Q(code__icontains=term) | Q(item__icontains=term))
    if request.GET.get("check"):
        current = current.filter(Q(overlap=True) | Q(repeated=True))
        legacy = legacy.filter(overlap=True)
    headings = ["Kaynak", "Kayıt", "Malzeme", "Lot", "Birim", "Serbest", "Ayrılan", "Toplam", "Tüketilen rezervasyon", "Karışım sarfı", "Ek fire", "İnceleme"]
    if request.GET.get("export") == "csv":
        rows = (record(lot, old) for qs, old in [(current, False), (legacy, True)] for lot in qs.iterator())
        return export_rows("stok-kontrol", [{"label": title} for title in headings], rows)
    tables = []
    for qs, old, key, label in [(current, False, "plan", "Planlama"), (legacy, True, "old", "Eski stok")]:
        page = Paginator(qs, 30).get_page(request.GET.get(key))
        tables.append((label, key, page, [record(lot, old) for lot in page]))
    return render(request, "inventory_audit.html", dict(title="Stok uzlaştırma", tables=tables,
                                                       headings=headings, term=term))


@require_GET
def reservations(request, cid):
    qs = MaterialAllocation.objects.filter(
        requirement__order__company_id=cid, requirement__material__company_id=cid,
        lot__material_id=F("requirement__material_id")
    ).select_related("requirement__order", "lot__material", "release__actor", "receipt").order_by("-pk")
    term = request.GET.get("q", "").strip()[:100]
    if term:
        qs = qs.filter(Q(requirement__order__number__icontains=term) | Q(lot__code__icontains=term) |
                       Q(lot__material__name__icontains=term))
    state = request.GET.get("state")
    if state == "released":
        qs = qs.filter(release__isnull=False)
    elif state == "active":
        qs = qs.filter(release__isnull=True, consumed__lt=F("quantity"))
    elif state == "used":
        qs = qs.filter(consumed__gt=0)
    return render(request, "reservations.html", dict(title="Rezervasyon geçmişi", term=term,
                  page=Paginator(qs, 30).get_page(request.GET.get("page"))))
