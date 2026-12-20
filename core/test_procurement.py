from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (AuditEvent, Company, Order, Membership, MaterialLot, MaterialAllocation, ReservationRelease,
                     Material, Receipt)
from .planning import send_to_planning, request_purchase, reserve
from .receiving import outstanding


class RegisterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")
        cls.order = Order.objects.get(number="5444")
        cls.company = cls.order.company
        cls.cid = cls.company.pk
        cls.other = Company.objects.get(name="Örnek Ticaret")
        cls.user = User.objects.create_user("buyer")
        cls.member = Membership.objects.create(company=cls.company, user=cls.user, manager=True, inspector=True)
        Membership.objects.create(company=cls.other, user=cls.user)
        send_to_planning(cls.cid, cls.order.pk)
        cls.requirement = cls.order.requirements.get()
        cls.lot = MaterialLot.objects.create(material=cls.requirement.material, code="LOT-01", available=80)

    def setUp(self):
        self.client.force_login(self.user)

    def url(self, name, *args):
        return reverse(name, args=[self.cid, *args])

    def purchase(self):
        request_purchase(self.cid, self.order.pk, self.requirement.pk, self.order.due)
        return self.requirement.purchase

    def allocate(self):
        reserve(self.cid, self.order.pk, self.requirement.pk, self.lot.pk, "24.125")
        return MaterialAllocation.objects.get()

    def release(self, a, reason="Yanlış lot"):
        return self.client.post(self.url("plan_action", self.order.pk),
                                {"action": "release", "allocation": a.pk, "reason": reason})

    def test_report_and_release(self):
        a = self.allocate()
        def check(available, held):
            response = self.client.get(self.url("inventory_audit"), {"check": 1})
            self.assertContains(response, "İki listede aynı lot kodu", count=2)
            values = response.context["tables"][0][3][0]
            self.assertEqual(values[5:8], [Decimal(available), Decimal(held), 80])
            self.assertEqual(response.context["tables"][1][3][0][7], 160)
        check("55.875", "24.125")
        self.assertContains(self.client.get(self.url("plan_order", self.order.pk)), "rezervasyonu geri al")
        self.assertEqual(self.release(a).status_code, 302)
        self.assertContains(self.release(a), "daha önce geri alındı")
        self.assertEqual(ReservationRelease.objects.get().actor, self.user)
        self.assertEqual(self.requirement.shortage, 64)
        self.assertContains(self.client.get(self.url("reservations"), {"state": "released"}), "Yanlış lot")
        check("80", "0")
        self.assertEqual(self.purchase().quantity, 64)

    def test_release_controls(self):
        a = self.allocate()
        self.assertContains(self.release(a, " "), "gerekçesi")
        self.member.manager = False
        self.member.save()
        self.assertEqual(self.release(a).status_code, 403)
        self.member.manager = True
        self.member.save()
        purchase = self.purchase()
        self.assertEqual(purchase.quantity, Decimal("39.875"))
        self.assertContains(self.release(a), "Satın almaya bağlı")
        self.assertFalse(ReservationRelease.objects.exists())
        self.assertEqual(self.requirement.reserved, Decimal("24.125"))

    def test_pending_rejection_and_replacement(self):
        purchase = self.purchase()
        purchase.deadline = timezone.localdate() - timedelta(days=1)
        purchase.save()
        register = self.url("purchasing")
        self.assertContains(self.client.get(register, {"state": "late"}), "Gecikti")
        self.client.post(self.url("purchase_action", purchase.pk), {"supplier": "Sac A"})
        self.client.post(self.url("purchase_action", purchase.pk), {"supplier": "Sac B"})
        purchase.refresh_from_db()
        self.assertEqual(purchase.supplier, "Sac A")

        def receive(ref, qty):
            self.client.post(self.url("deliver", purchase.pk), dict(reference=ref, lot_code=ref, quantity=qty))
            return Receipt.objects.get(reference=ref)

        def verify(state, expected):
            response = self.client.get(register, {"state": state, "supplier": "Sac A", "q": "5444"})
            row = response.context["rows"][0][0]
            self.assertEqual((row.pending_qty, row.accepted_qty, row.rejected_qty, row.open_qty), expected)
            self.assertEqual(row.open_qty, outstanding(purchase))

        r1 = receive("A", 40)
        r2 = receive("B", 24)
        verify("pending", (64, 0, 0, 0))
        self.assertNotContains(self.client.get(register, {"state": "late"}), "5444")
        self.client.post(self.url("inspect", r1.pk), {"accepted": 38, "reason": "Hasar"})
        verify("rejected", (24, 38, 2, 2))
        self.client.post(self.url("inspect", r2.pk), {"accepted": 24})
        verify("late", (0, 62, 2, 2))
        r3 = receive("C", 2)
        self.client.post(self.url("inspect", r3.pk), {"accepted": 2})
        verify("received", (0, 64, 2, 0))
        self.assertEqual(self.requirement.shortage, 0)
        self.assertContains(self.client.get(self.url("reservations")), "Mal kabul · ", count=3)
        self.assertContains(self.release(Receipt.objects.get(pk=r3.pk).allocation), "Satın almaya bağlı")

    def test_filters_and_personal_csv(self):
        purchase = self.purchase()
        self.client.post(self.url("purchase_action", purchase.pk), {"supplier": "=Firma"})
        url = self.url("purchase_personal")
        self.assertContains(self.client.get(url), "Teslim bekleyen")
        self.assertRedirects(self.client.post(url, {"column": ["supplier", "number"]}), self.url("purchasing"))
        def csv(**params):
            return self.client.get(self.url("purchasing"), dict(export="csv", **params)).content.decode("utf-8-sig")
        self.assertEqual(csv(start=purchase.deadline, end=purchase.deadline).splitlines(),
                         ["Tedarikçi;Sipariş", "'=Firma;5444"])
        self.assertNotIn("5444", csv(supplier="başka"))
        self.assertContains(self.client.get(self.url("purchasing"), {"start": "2026-01-01", "end": "2025-01-01"}),
                            "Başlangıç tarihi")

    def test_company_isolation_and_closed_modules(self):
        a = self.allocate()
        purchase = self.purchase()
        for route in ["purchasing", "inventory_audit", "reservations"]:
            response = self.client.get(reverse(route, args=[self.other.pk]), {"export": "csv"})
            self.assertNotContains(response, "5444")
            self.assertNotContains(response, "DEMO-SAC")
        self.assertEqual(self.client.post(reverse("purchase_action", args=[self.other.pk, purchase.pk]),
                                          {"supplier": "B"}).status_code, 404)
        self.company.enabled_modules = ["planning"]
        self.company.save()
        for route in ["purchasing", "inventory_audit", "reservations", "purchase_personal"]:
            self.assertEqual(self.client.get(self.url(route)).status_code, 404)
        self.assertEqual(self.release(a).status_code, 404)
        self.assertEqual(self.client.post(self.url("purchase_action", purchase.pk), {"supplier": "B"}).status_code, 404)
        purchase.refresh_from_db()
        self.assertEqual(purchase.status, "requested")

    def test_purchase_order_requires_approver_and_is_audited(self):
        purchase = self.purchase()
        approver = User.objects.create_user("buyer-approver")
        Membership.objects.create(company=self.company, user=approver, enabled_modules=["purchasing"])
        self.client.force_login(approver)
        response = self.client.post(self.url("purchase_action", purchase.pk), {"supplier": "Sac A"})
        self.assertEqual(response.status_code, 403)
        denied = AuditEvent.objects.get(route="purchase_action", actor=approver)
        self.assertEqual(denied.outcome, "rejected")

        Membership.objects.filter(company=self.company, user=approver).update(purchase_approver=True)
        response = self.client.post(self.url("purchase_action", purchase.pk), {"supplier": "Sac A"})
        self.assertEqual(response.status_code, 302)
        purchase.refresh_from_db()
        self.assertEqual(purchase.status, "ordered")
        completed = AuditEvent.objects.filter(route="purchase_action", actor=approver).latest("pk")
        self.assertEqual(completed.outcome, "completed")
        self.assertEqual(completed.object_id, str(purchase.pk))

    def test_duplicate_lot_signal(self):
        MaterialLot.objects.create(material=self.requirement.material, code="lOt-01", available=3)
        mat = Material.objects.create(name="Başka", code="OTHER", company=self.other, unit="kg", kind="raw")
        MaterialLot.objects.create(material=mat, code="PRIVATE", available=10)
        response = self.client.get(self.url("inventory_audit"), {"export": "csv"})
        csv = response.content.decode("utf-8-sig")
        self.assertEqual(csv.count("tekrarlanan lot kodu"), 2)
        self.assertNotIn("PRIVATE", csv)
