"""Module identifiers are persisted. Company names never control permissions."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Module:
    label: str
    description: str
    route: str = ""


MODULES = {
    "sales": Module("Satış ve pazarlama", "Sipariş girişi, müşteri talepleri ve ekler", "workspace"),
    "products": Module("Ürünler", "Ürün kimliği ve ürün kartları", "catalog"),
    "recipes": Module("Reçeteler", "Bağımsız reçeteler, bileşenler ve ürün bağlantıları", "recipes"),
    "laboratory": Module("Laboratuvar", "Numune, test sonucu, onay ve laboratuvar lotu", "laboratory"),
    "stock": Module("Stok", "Lot girişi ve rezervasyonlar", "stock"),
    "planning": Module("Üretim planlama", "Reçeteden ihtiyaç hesaplama ve operasyon terminleri", "planning"),
    "purchasing": Module("Satın alma", "Malzeme talepleri ve tedarikçi takibi", "purchasing"),
    "receiving": Module("Mal kabul ve giriş kalite", "Kısmi teslim, kontrol ve siparişe ayırma", "receiving"),
    "molds": Module("Kalıphane", "Kalıp seçimi, talep ve üretim takibi", "moldshop"),
    "jobs": Module("İş emirleri", "Üretim, tüketim ve kalite bildirimleri", "jobs"),
    "technical": Module("Teknik sipariş alanları", "Ebat, tip, kalıp, hacim, seri, lot ve sorumlu"),
}
TRADE = ["sales", "products", "stock", "purchasing"]
PROFILES = {
    "trade": ("Ticaret", TRADE),
    "factory": ("Üretim", TRADE + ["recipes", "laboratory", "planning", "jobs", "technical"]),
    "molding": ("Kalıplı üretim", list(MODULES)),
}


def active_modules(company):
    selected = company.enabled_modules
    if selected is None:
        selected = list(MODULES) if company.manufacturing else TRADE
    elif "catalog" in selected:
        selected = [key for key in selected if key != "catalog"]
        selected.extend(key for key in ("products", "recipes") if key not in selected)
    return {key: module for key, module in MODULES.items()
            if key in selected}


def member_modules(company, membership=None):
    """A user's grants can only narrow the company's enabled modules."""
    enabled = active_modules(company)
    if membership is None or membership.enabled_modules is None:
        return enabled
    allowed = set(membership.enabled_modules)
    return {key: spec for key, spec in enabled.items() if key in allowed}
