from datetime import date
from django.core.management.base import BaseCommand
from django.db import transaction
from core.models import Company, Lot, Order, Product


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, *args, **kwargs):
        for name, factory, number, item, material, stock, ratio in [
            ("Özdekan", True, "5444", "Elastomer mesnet", "Sac", 160, 8),
            ("Örnek Ticaret", False, "T-100", "Bağlantı seti", "Bağlantı seti", 90, 1),
        ]:
            company, _ = Company.objects.get_or_create(name=name, defaults={"manufacturing": factory})
            lot, _ = Lot.objects.get_or_create(company=company, code="LOT-01", defaults={"item": material, "available": stock})
            product, _ = Product.objects.get_or_create(company=company, name=item, defaults={
                "stock": lot, "units_per_item": ratio, "work_center": "Pres 7" if factory else ""})
            Order.objects.get_or_create(company=company, number=number, defaults={
                "product": product, "customer": "Demo müşteri", "quantity": 8, "due": date(2026, 12, 7)})
