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
        purchase.refresh_from_db()
        self.assertEqual(purchase.status, "requested")
        response = self.client.post(reverse("purchase_action", args=[self.company.pk, purchase.pk]),
                                    {"supplier": "Tedarikçi A"})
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

    def test_rubber_batch_released_only_after_retest(self):
        from .models import MaterialLot, Recipe
        Membership.objects.filter(user=self.user).update(manager=True, enabled_modules=None)
        self.company.enabled_modules = ["laboratory", "stock", "recipes", "products"]
        self.company.save()
        raw = MaterialLot.objects.create(material=self.material, available=20, code="R1")
        output = Material.objects.create(company=self.company, kind="semi", name="Hamur", code="H", unit="kg")
        recipe = Recipe.objects.create(company=self.company, code="R", kind="formula", state="active",
                                       name="Karışım", output_quantity=10, output_unit="kg")
        line = recipe.components.create(material=self.material, quantity=10)
        payload = {"action": "mix", "token": "22898123-5dad-4ae6-8140-000000000001", "formula": recipe.pk, "material": output.pk,
                   "batch": "5", "quantity": "0.1", "date": "2026-12-28", str(line.pk): raw.pk}
        self.assertEqual(self.client.post(self.url(), payload).status_code, 302)
        self.client.post(self.url(), payload)
        sample = LabSample.objects.get(formula=recipe)
        raw.refresh_from_db()
        self.assertEqual(raw.available, 15)
        self.assertContains(self.client.get(self.url()), "Kopma dayanımı")
        for stage, values in [(1, ["65", "400", "18", "1.2"]), (2, ["20", "3", "1:05", "2:00", "3:09"])]:
            self.client.post(self.url(), {"action": "approve", "sample": sample.pk})
            self.assertFalse(output.lots.exists())
            response = self.client.post(self.url(), {"action": "stage", "stage": stage, "sample": sample.pk,
                "date": "2026-12-29", "outcome": "pass", **{f"value{i}": v for i, v in enumerate(values)}})
            self.assertEqual(response.status_code, 302)
        self.client.post(self.url(), {"action": "approve", "sample": sample.pk})
        self.assertEqual(output.lots.get().available, 5)
        self.assertEqual(output.lots.get().mix_sample.inputs.get().lot, raw)
        self.assertEqual(sample.results.count(), 9)

    def test_product_sample_uses_card_unit(self):
        product = Order.objects.filter(company=self.company).first().product
        response = self.client.post(self.url(), {"action": "sample", "product": product.pk,
            "quantity": "1", "collected_at": "2026-12-28", "supplier": "A", "pieces": 1, "rubber": "on"})
        self.assertEqual(response.status_code, 302)
        sample = LabSample.objects.get(product=product)
        self.assertEqual(sample.unit, product.unit)
        self.assertEqual(sample.supplier_card.name, "A")

    def test_sample_correction_and_failed_physical_test(self):
        sample = self.create_sample()
        page = self.client.get(self.url(), {"tab": "new", "edit": sample.pk})
        self.assertContains(page, 'value="2026-12-20"')
        response = self.client.post(self.url(), {
            "action": "sample", "edit": sample.pk, "rubber": "on", "material": self.material.pk,
            "quantity": "2", "collected_at": "2026-12-20", "supplier_card": sample.supplier_card_id,
        }, follow=True)
        self.assertContains(response, "Fiziksel testler")
        self.assertNotContains(response, 'value="approve"')
        self.assertEqual(LabSample.objects.count(), 1)
        physical = {"action": "stage", "stage": "1", "sample": sample.pk,
                    "date": "2026-12-19", "outcome": "fail", "value0": "60",
                    "value1": "300", "value2": "10", "value3": "1.2"}
        response = self.client.post(self.url(), physical)
        self.assertContains(response, "öncesinde olamaz")
        self.assertFalse(sample.results.exists())
        physical["date"] = "2026-12-20"
        response = self.client.post(self.url(), physical, follow=True)
        self.assertContains(response, "ret bekliyor")
        self.assertContains(response, "Reometre testleri")
        self.client.post(self.url(), {**physical, "stage": "2", "outcome": "pass",
                                     "value2": "1:00", "value3": "2:00", "value4": "3:00"})
        self.assertEqual(sample.results.count(), 9)
        self.client.post(self.url(), {"action": "approve", "sample": sample.pk})
        sample.refresh_from_db()
        self.assertEqual(sample.status, "pending")
        self.assertEqual(self.client.get(self.url(), {"tab": "new", "edit": sample.pk}).status_code, 404)

    def test_lot_transfer_requires_purchasing_and_preserves_errors(self):
        lot = self.make_approved_lot()
        payload = {"action": "purchase_transfer", "lot": lot.pk, "mode": "new"}
        self.assertContains(self.client.post(self.url(), payload), "miktar zorunludur")
        Membership.objects.filter(user=self.user).update(enabled_modules=["laboratory"])
        self.assertNotContains(self.client.get(self.url(), {"tab": "lots"}), "Satın almaya aktar")
        self.assertEqual(self.client.post(self.url(), payload).status_code, 403)
        self.assertFalse(lot.purchase_requests.exists())
