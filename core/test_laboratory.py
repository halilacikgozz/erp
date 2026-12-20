from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import (AuditEvent, Company, LabSample, LabSampleLot, LabTestResult, Material, Membership,
                     MaterialRequirement, Order, PurchaseRequest)


class LaboratoryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")
        cls.company = Company.objects.get(name="Özdekan")
        cls.material = Material.objects.create(company=cls.company, code="LAB-M1", name="Numune malzeme",
                                               kind="raw", unit="kg")
        cls.user = User.objects.create_user("laboratuvar")
        Membership.objects.create(company=cls.company, user=cls.user,
                                  enabled_modules=["laboratory", "purchasing", "receiving", "stock"],
                                  lab_technician=True, lab_approver=True, purchase_approver=True,
                                  receiver=True, inspector=True)

    def setUp(self):
        self.client.force_login(self.user)

    def url(self):
        return reverse("laboratory", args=[self.company.pk])

    def create_sample(self, quantity="1.000", source_lot="K-1"):
        response = self.client.post(self.url(), {
            "action": "sample", "material": self.material.pk, "product": "", "supplier": "Tedarikçi A",
            "source_lot": source_lot, "quantity": quantity, "unit": "kg",
            "collected_at": "2026-12-20", "description": "İlk numune",
        })
        self.assertEqual(response.status_code, 302)
        return LabSample.objects.latest("pk")

    def add_result(self, sample, outcome="pass"):
        response = self.client.post(self.url(), {
            "action": "result", "sample": sample.pk, "test_name": "Sertlik", "method": "Cihaz A",
            "measured_value": "65", "unit": "Shore A", "acceptance_criteria": "60-70", "outcome": outcome,
            "note": "",
        })
        self.assertEqual(response.status_code, 302)

    def make_approved_lot(self):
        sample = self.create_sample()
        self.add_result(sample)
        self.client.post(self.url(), {"action": "approve", "sample": sample.pk})
        self.client.post(self.url(), {"action": "make_lot", "samples": [sample.pk]})
        return LabSampleLot.objects.get(company=self.company)

    def test_module_and_role_gates(self):
        Membership.objects.filter(user=self.user).update(enabled_modules=["sales"])
        self.assertEqual(self.client.get(self.url()).status_code, 404)
        Membership.objects.filter(user=self.user).update(enabled_modules=["laboratory"], lab_technician=False)
        self.assertEqual(self.client.post(self.url(), {"action": "sample"}).status_code, 403)

    def test_approval_requires_successful_test_and_rejection_reason(self):
        sample = self.create_sample()
        self.assertEqual(self.client.post(self.url(), {"action": "approve", "sample": sample.pk}).status_code, 200)
        sample.refresh_from_db()
        self.assertEqual(sample.status, "pending")
        self.add_result(sample, "fail")
        self.client.post(self.url(), {"action": "approve", "sample": sample.pk})
        sample.refresh_from_db()
        self.assertEqual(sample.status, "pending")
        self.assertEqual(self.client.post(self.url(), {"action": "reject", "sample": sample.pk}).status_code, 200)
        sample.refresh_from_db()
        self.assertEqual(sample.status, "pending")
        self.client.post(self.url(), {"action": "reject", "sample": sample.pk, "reason": "Kriter dışı"})
        sample.refresh_from_db()
        self.assertEqual(sample.status, "rejected")
        self.assertEqual(sample.decided_by, self.user)

    def test_approved_samples_combine_into_single_lab_lot_without_stock(self):
        samples = [self.create_sample("1.250"), self.create_sample("2.500")]
        for sample in samples:
            self.add_result(sample)
            response = self.client.post(self.url(), {"action": "approve", "sample": sample.pk})
            self.assertEqual(response.status_code, 302)
        before_stock_count = self.material.lots.count()
        response = self.client.post(self.url(), {"action": "make_lot", "samples": [s.pk for s in samples]})
        self.assertEqual(response.status_code, 302)
        lot = LabSampleLot.objects.get(company=self.company)
        self.assertEqual(lot.sample_quantity, Decimal("3.750"))
        self.assertEqual(lot.samples.count(), 2)
        self.assertEqual(self.material.lots.count(), before_stock_count)
        self.assertEqual(AuditEvent.objects.filter(route="laboratory", outcome="completed").count(), 7)

    def test_different_source_lots_combine_with_trace_kept_on_samples(self):
        a, b = self.create_sample(source_lot="A"), self.create_sample(source_lot="B")
        for sample in (a, b):
            self.add_result(sample)
            self.client.post(self.url(), {"action": "approve", "sample": sample.pk})
        response = self.client.post(self.url(), {"action": "make_lot", "samples": [a.pk, b.pk]})
        self.assertEqual(response.status_code, 302)
        lot = LabSampleLot.objects.get(company=self.company)
        self.assertEqual(lot.samples.count(), 2)
        self.assertEqual(lot.source_lot, "")
        self.assertEqual(a.source_lot, "A")
        self.assertEqual(b.source_lot, "B")

    def test_lab_lot_can_attach_to_existing_order_purchase_request(self):
        lot = self.make_approved_lot()
        order = Order.objects.filter(company=self.company).first()
        requirement = MaterialRequirement.objects.create(order=order, material=self.material, quantity="12.000")
        purchase = PurchaseRequest.objects.create(requirement=requirement, company=self.company,
                                                  material=self.material, quantity="12.000", deadline=order.due)
        response = self.client.post(self.url(), {
            "action": "purchase_transfer", "lot": lot.pk, "mode": "existing", "purchase": purchase.pk,
        })
        self.assertEqual(response.status_code, 302)
        purchase.refresh_from_db()
        self.assertEqual(purchase.lab_lot, lot)
        self.assertEqual(purchase.requirement, requirement)
        self.assertEqual(AuditEvent.objects.filter(route="laboratory", outcome="completed").count(), 5)

    def test_lab_lot_can_create_independent_purchase_request_once(self):
        lot = self.make_approved_lot()
        payload = {"action": "purchase_transfer", "lot": lot.pk, "mode": "new",
                   "quantity": "25.500", "deadline": "2027-01-15"}
        response = self.client.post(self.url(), payload)
        self.assertEqual(response.status_code, 302)
        purchase = PurchaseRequest.objects.get(lab_lot=lot)
        self.assertIsNone(purchase.requirement)
        self.assertEqual(purchase.company, self.company)
        self.assertEqual(purchase.material, self.material)
        self.assertEqual(purchase.quantity, Decimal("25.500"))
        self.assertEqual(self.client.post(self.url(), payload).status_code, 200)
        self.assertEqual(PurchaseRequest.objects.filter(lab_lot=lot).count(), 1)

    def test_independent_lab_request_reaches_purchase_and_receiving(self):
        lot = self.make_approved_lot()
        self.client.post(self.url(), {"action": "purchase_transfer", "lot": lot.pk, "mode": "new",
                                      "quantity": "25.500", "deadline": "2027-01-15"})
        purchase = PurchaseRequest.objects.get(lab_lot=lot)
        self.assertContains(self.client.get(reverse("purchasing", args=[self.company.pk])), lot.code)
        response = self.client.post(reverse("purchase_action", args=[self.company.pk, purchase.pk]),
                                    {"supplier": "Tedarikçi B"})
        self.assertEqual(response.status_code, 302)
        response = self.client.post(reverse("deliver", args=[self.company.pk, purchase.pk]), {
            "reference": "IRS-1", "lot_code": "TED-LOT-1", "quantity": "20.000",
        })
        self.assertEqual(response.status_code, 302)
        receipt = purchase.receipts.get(reference="IRS-1")
        response = self.client.post(reverse("inspect", args=[self.company.pk, receipt.pk]),
                                    {"accepted": "20.000", "reason": ""})
        self.assertEqual(response.status_code, 302)
        receipt.refresh_from_db()
        self.assertEqual(receipt.accepted, Decimal("20.000"))
        self.assertIsNone(receipt.allocation)
        self.assertEqual(purchase.material.lots.get(code="TED-LOT-1").available, Decimal("20.000"))
