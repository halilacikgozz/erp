from uuid import uuid4
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from .models import Order


class AuthenticatedCase(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        self.client.force_login(get_user_model().objects.create(username="tester", is_superuser=True))


class DemoFlowTests(AuthenticatedCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")

    def act(self, order, action, qty, **fields):
        url = reverse("change", args=[order.company_id, order.pk])
        response = self.client.post(url, {"token": uuid4(), "action": action, "qty": qty, **fields}, follow=True)
        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()

    def test_manufacturing(self):
        order = Order.objects.get(number="5444")
        self.act(order, "start", 1)
        self.assertEqual(order.reserved, 64)
        self.act(order, "produce", 5, consumed=40)
        self.act(order, "approve", 4)
        self.act(order, "ship", 5)
        self.assertEqual(order.shipped, 0)
        self.act(order, "ship", 4)
        self.assertEqual((order.to_make, order.pending, order.remaining), (3, 1, 4))

    def test_trade(self):
        order = Order.objects.get(number="T-100")
        self.act(order, "start", 1)
        self.act(order, "ship", 8)
        self.assertEqual((order.remaining, order.reserved), (0, 0))


from datetime import date
from decimal import Decimal
from tempfile import TemporaryDirectory
from django.test import override_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import (AuditEvent, Company, Product, Material, MaterialLot, Recipe, RecipeLine, MaterialRequirement,
                     PurchaseRequest, Mold, MoldRequirement, PlannedOperation, OrderAttachment)
from .planning import send_to_planning, reserve, request_purchase


class PlanningFlowTests(AuthenticatedCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = Company.objects.create(name="Fabrika", manufacturing=True)
        cls.other = Company.objects.create(name="Diğer", manufacturing=True)
        cls.product = Product.objects.create(company=cls.company, name="Mesnet")
        cls.metal = Material.objects.create(company=cls.company, code="M1", name="Metal", kind="semi", unit="adet")
        cls.rubber = Material.objects.create(company=cls.company, code="H1", name="Hamur", kind="raw", unit="kg")
        RecipeLine.objects.create(product=cls.product, material=cls.metal, quantity=8)
        RecipeLine.objects.create(product=cls.product, material=cls.rubber, quantity="1.250")
        cls.lot = MaterialLot.objects.create(material=cls.metal, code="L1", available=40)
        cls.order = Order.objects.create(company=cls.company, product=cls.product, number="5444",
                                       customer="Müşteri", quantity=8, due=date(2026, 12, 31))

    def url(self, name, *extra):
        return reverse(name, args=[self.company.pk, *extra])

    def send(self):
        send_to_planning(self.company.pk, self.order.pk)
        return self.order.requirements.get(material=self.metal)

    def test_recipe_snapshot_and_repeat_submission(self):
        req = self.send()
        self.assertEqual(req.quantity, 64)
        self.assertEqual(self.order.requirements.get(material=self.rubber).quantity, Decimal("10.000"))
        RecipeLine.objects.filter(product=self.product, material=self.metal).update(quantity=9)
        self.send()
        self.assertEqual(self.order.requirements.count(), 2)
        req.refresh_from_db()
        self.assertEqual(req.quantity, 64)

    def test_partial_reservation_then_purchase_shortage(self):
        req = self.send()
        reserve(self.company.pk, self.order.pk, req.pk, self.lot.pk, "40")
        self.lot.refresh_from_db()
        self.assertEqual(self.lot.available, 0)
        self.assertEqual(req.shortage, 24)
        request_purchase(self.company.pk, self.order.pk, req.pk, date(2026, 12, 20))
        self.assertEqual(req.purchase.quantity, 24)
        with self.assertRaises(ValueError):
            request_purchase(self.company.pk, self.order.pk, req.pk, date(2026, 12, 20))
        self.assertEqual(PurchaseRequest.objects.count(), 1)

    def test_overallocation_and_invalid_decimals_leave_stock_unchanged(self):
        req = self.send()
        for qty in ["41", "0", "-1", "NaN", "Infinity", "0.0001"]:
            with self.assertRaises(ValueError):
                reserve(self.company.pk, self.order.pk, req.pk, self.lot.pk, qty)
        self.lot.refresh_from_db()
        self.assertEqual(self.lot.available, 40)
        self.assertEqual(req.reserved, 0)

    def test_multiple_orders_cannot_reuse_reserved_stock(self):
        req = self.send()
        second = Order.objects.create(company=self.company, product=self.product, number="5445", customer="B", quantity=8, due=self.order.due)
        send_to_planning(self.company.pk, second.pk)
        reserve(self.company.pk, self.order.pk, req.pk, self.lot.pk, "40")
        with self.assertRaises(ValueError):
            reserve(self.company.pk, second.pk, second.requirements.get(material=self.metal).pk, self.lot.pk, "1")

    def test_purchase_locks_further_reservation(self):
        req = self.send()
        request_purchase(self.company.pk, self.order.pk, req.pk, self.order.due)
        with self.assertRaises(ValueError):
            reserve(self.company.pk, self.order.pk, req.pk, self.lot.pk, "1")

    def test_full_stock_requires_no_purchase(self):
        req = self.send()
        self.lot.available = 100
        self.lot.save()
        reserve(self.company.pk, self.order.pk, req.pk, self.lot.pk, "64")
        with self.assertRaises(ValueError):
            request_purchase(self.company.pk, self.order.pk, req.pk, self.order.due)

    def test_deadline_after_order_due_rejected(self):
        req = self.send()
        with self.assertRaises(ValueError):
            request_purchase(self.company.pk, self.order.pk, req.pk, date(2027, 1, 1))
        response = self.client.post(self.url("plan_action", self.order.pk), {
            "action": "operation", "name": "Kesme", "kind": "internal", "responsible": "Metalhane", "deadline": "2027-01-01"})
        self.assertContains(response, "sipariş termininden sonra olamaz")
        self.assertFalse(PlannedOperation.objects.exists())

    def test_molds_and_internal_external_operations(self):
        self.send()
        mold = Mold.objects.create(company=self.company, code="K1", name="Mevcut")
        url = self.url("plan_action", self.order.pk)
        for data in [
            {"action": "mold", "mold": mold.pk, "description": "Mevcut kalıp", "deadline": "2026-12-20"},
            {"action": "mold", "description": "Yeni kalıp", "deadline": "2026-12-22"},
            {"action": "operation", "name": "Delme", "kind": "internal", "responsible": "Atölye", "deadline": "2026-12-23"},
            {"action": "operation", "name": "Kaplama", "kind": "external", "responsible": "Dış hizmet", "deadline": "2026-12-24"}]:
            self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.order.mold_requirements.filter(status="ready").count(), 1)
        req = self.order.mold_requirements.get(status="requested")
        self.assertEqual(self.client.post(self.url("mold_action", req.pk), {"code": "K2"}).status_code, 302)
        req.refresh_from_db()
        self.assertEqual(req.status, "ready")
        self.assertEqual(req.mold.code, "K2")
        self.assertContains(self.client.get(self.url("purchasing")), "Kaplama")
        self.assertEqual(self.order.operations.count(), 2)

    def test_file_upload_download_and_freeze_after_submission(self):
        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            file = SimpleUploadedFile("teknik.pdf", b"%PDF-1.4 test", content_type="application/pdf")
            self.assertEqual(self.client.post(self.url("order_details", self.order.pk), {"details": "300 x 400", "files": file}).status_code, 302)
            attachment = self.order.attachments.get()
            response = self.client.get(self.url("download", attachment.pk))
            self.assertEqual(b"".join(response.streaming_content), b"%PDF-1.4 test")
            self.assertEqual(self.client.get(reverse("download", args=[self.other.pk, attachment.pk])).status_code, 404)
            self.send()
            self.client.post(self.url("order_details", self.order.pk), {"details": "değiştir"})
            self.order.refresh_from_db()
            self.assertEqual(self.order.details, "300 x 400")

    def test_disallowed_attachment_rejected_without_partial_save(self):
        file = SimpleUploadedFile("x.html", b"<script>bad</script>")
        response = self.client.post(self.url("order_details", self.order.pk), {"details": "x", "files": file})
        self.assertContains(response, "Dosya başına sınır")
        self.assertEqual(OrderAttachment.objects.count(), 0)
        self.order.refresh_from_db()
        self.assertEqual(self.order.details, "")

    def test_cross_company_material_lot_and_mold_rejected(self):
        req = self.send()
        material = Material.objects.create(company=self.other, code="X", name="Başka", kind="raw", unit="kg")
        lot = MaterialLot.objects.create(material=material, code="X", available=100)
        url = self.url("plan_action", self.order.pk)
        self.assertEqual(self.client.post(url, {"action": "reserve", "requirement": req.pk, "lot": lot.pk, "quantity": 1}).status_code, 404)
        recipe = Recipe.objects.create(company=self.company, code="DRAFT", name="Taslak")
        response = self.client.post(self.url("recipes"), {"action": "component", "recipe": recipe.pk,
            "material": material.pk, "quantity": 1, "scrap_percent": 0})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(recipe.components.exists())
        mold = Mold.objects.create(company=self.other, code="Y", name="Başka")
        response = self.client.post(url, {"action": "mold", "mold": mold.pk, "description": "X", "deadline": "2026-12-20"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.order.mold_requirements.count(), 0)
        self.assertEqual(self.client.get(reverse("plan_order", args=[self.other.pk, self.order.pk])).status_code, 404)

    def test_missing_recipe_cannot_be_sent(self):
        self.product.recipe_lines.all().delete()
        response = self.client.post(self.url("submit_planning", self.order.pk))
        self.assertContains(response, "en az bir malzeme")
        self.order.refresh_from_db()
        self.assertEqual(self.order.stage, "draft")

    def test_all_pages_render_and_legacy_workflow_is_blocked(self):
        self.send()
        for name, extra in [("catalog", []), ("recipes", []), ("workspace", []), ("order", [self.order.pk]),
                            ("planning", []), ("plan_order", [self.order.pk]), ("purchasing", []), ("moldshop", [])]:
            response = self.client.get(self.url(name, *extra))
            self.assertEqual(response.status_code, 200)
        response = self.client.post(self.url("change", self.order.pk), {"token": uuid4(), "action": "start"})
        self.assertContains(response, "yeni üretim planlama akışındadır")

    def test_supplier_order_status(self):
        req = self.send()
        request_purchase(self.company.pk, self.order.pk, req.pk, self.order.due)
        purchase = req.purchase
        response = self.client.post(self.url("purchase_action", purchase.pk), {"supplier": "Tedarikçi A"})
        self.assertEqual(response.status_code, 302)
        purchase.refresh_from_db()
        self.assertEqual((purchase.supplier, purchase.status), ("Tedarikçi A", "ordered"))

    def test_new_catalog_product_can_be_ordered(self):
        response = self.client.post(self.url("create"), {"product": self.product.pk, "number": "Yeni", "customer": "A", "quantity": 3, "due": "2026-12-30"})
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get(number="Yeni")
        event = AuditEvent.objects.get(route="create", object_id=str(order.pk))
        self.assertEqual((event.action, event.actor.get_username(), event.outcome),
                         ("Sipariş oluşturma", "tester", "completed"))
        self.assertContains(self.client.get(self.url("order", order.pk)), "Üretim planlamaya gönder")


class OrderTechnicalFieldsTests(AuthenticatedCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = Company.objects.create(name="Teknik Fabrika", manufacturing=True)
        cls.product = Product.objects.create(company=cls.company, name="Elastomer mesnet")
        cls.payload = {
            "number": "6001-1", "customer": "Firma", "product": cls.product.pk,
            "quantity": "8", "due": "2026-12-31", "product_size": "300 × 400 × 80 mm",
            "product_type": "Takviyesiz mesnet", "mold_numbers": "K-01, K-02",
            "volume_per_piece": "9.220", "serial_start": "15", "lot_number": "LOT-26",
            "responsible_person": "Ahmet Yılmaz", "details": "Müşterinin ek talebi",
        }

    def test_order_creation_persists_parameters_and_volume_units(self):
        response = self.client.post(reverse("create", args=[self.company.pk]), self.payload)
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get(number="6001-1")
        for field in ["product_size", "product_type", "mold_numbers", "lot_number", "responsible_person", "details"]:
            self.assertEqual(getattr(order, field), self.payload[field])
        self.assertEqual(order.volume_per_piece, Decimal("9.220"))
        self.assertEqual(order.total_volume, Decimal("73.760"))
        self.assertEqual(order.serial_start, 15)
        self.assertEqual(order.quantity, 8)
        page = self.client.get(reverse("order", args=[self.company.pk, order.pk]))
        self.assertContains(page, "300 × 400 × 80 mm")

    def test_invalid_numeric_inputs_preserve_form_and_do_not_save(self):
        for field, value in [("volume_per_piece", "-1"), ("volume_per_piece", "0"),
                             ("volume_per_piece", "NaN"), ("volume_per_piece", "0.0001"),
                             ("serial_start", "0"), ("serial_start", "1.5"), ("quantity", "0")]:
            response = self.client.post(reverse("create", args=[self.company.pk]), {**self.payload, field: value})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["form"].errors)
            self.assertContains(response, self.payload["product_size"])
            self.assertFalse(Order.objects.exists())

    def test_empty_technical_fields_are_compatible_and_not_inferred(self):
        data = {k:self.payload[k] for k in ["number", "customer", "product", "quantity", "due"]}
        self.assertEqual(self.client.post(reverse("create", args=[self.company.pk]), data).status_code, 302)
        order = Order.objects.get()
        self.assertEqual(order.serial_start, 1)
        self.assertIsNone(order.volume_per_piece)
        self.assertEqual(order.product_size, "")

    def test_duplicate_and_foreign_product_do_not_create_orders(self):
        url = reverse("create", args=[self.company.pk])
        self.client.post(url, self.payload)
        response = self.client.post(url, self.payload)
        self.assertContains(response, "zaten kullanılıyor")
        other = Company.objects.create(name="Diğer teknik")
        product = Product.objects.create(company=other, name="Başka ürün")
        response = self.client.post(url, {**self.payload, "number": "6002", "product": product.pk})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertEqual(Order.objects.count(), 1)

    def test_edit_parameters_then_freeze_and_display_in_planning(self):
        self.client.post(reverse("create", args=[self.company.pk]), self.payload)
        order = Order.objects.get()
        url = reverse("order_details", args=[self.company.pk, order.pk])
        data = {**self.payload, "product_size": "400 × 500 mm"}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.product_size, "400 × 500 mm")
        material = Material.objects.create(company=self.company, code="S1", name="Sac", kind="semi", unit="adet")
        RecipeLine.objects.create(product=self.product, material=material, quantity=8)
        send_to_planning(self.company.pk, order.pk)
        page = self.client.get(reverse("plan_order", args=[self.company.pk, order.pk]))
        for text in ["400 × 500 mm", "Takviyesiz mesnet", "K-01, K-02", "Ahmet Yılmaz", "LOT-26", "dm³/adet"]:
            self.assertContains(page, text)
        self.client.post(url, {**data, "product_size": "değiştir"})
        order.refresh_from_db()
        self.assertEqual(order.product_size, "400 × 500 mm")
        self.assertEqual(order.mold_requirements.count(), 0)  # Referans numarası fiziksel kalıp ataması değildir.

    def test_invalid_edit_does_not_overwrite_saved_parameters(self):
        self.client.post(reverse("create", args=[self.company.pk]), self.payload)
        order = Order.objects.get()
        response = self.client.post(reverse("order_details", args=[self.company.pk, order.pk]),
                                    {**self.payload, "volume_per_piece": "-1", "product_size": "hatalı"})
        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.product_size, self.payload["product_size"])
        self.assertEqual(order.volume_per_piece, Decimal("9.220"))

class OrderRecipeTests(PlanningFlowTests):
    def test_order_recipe_overrides_product_recipe_snapshot(self):
        from .models import OrderRecipeLine
        OrderRecipeLine.objects.create(order=self.order, material=self.rubber, quantity=Decimal("2.375"))
        send_to_planning(self.company.pk, self.order.pk)
        self.assertEqual(self.order.requirements.count(), 1)
        self.assertEqual(self.order.requirements.get().material, self.rubber)
        self.assertEqual(self.order.requirements.get().quantity, Decimal("19.000"))

    def test_order_screen_shows_default_and_custom_recipe_controls(self):
        from django.contrib.auth.models import User
        from .models import Membership, OrderRecipeLine
        actor = User.objects.create_user("recipe_screen")
        Membership.objects.create(company=self.company, user=actor, manager=True)
        self.client.force_login(actor)
        url = self.url("order", self.order.pk)
        self.assertContains(self.client.get(url), "Ürün varsayılan reçetesi kullanılır")
        OrderRecipeLine.objects.create(order=self.order, material=self.rubber, quantity=2)
        self.assertContains(self.client.get(url), "Bu sipariş kendi reçetesini kullanır")
        self.assertContains(self.client.get(url), "Sipariş reçetesini kaydet")

    def test_product_default_used_without_order_override(self):
        send_to_planning(self.company.pk, self.order.pk)
        self.assertEqual(self.order.requirements.count(), 2)
        self.assertEqual(self.order.requirements.get(material=self.metal).quantity, 64)

    def test_manager_can_set_custom_recipe_and_reset_default(self):
        from django.contrib.auth.models import User
        from .models import Membership, OrderRecipeLine, RecipeComponent
        actor = User.objects.create_user("recipe_admin")
        Membership.objects.create(company=self.company, user=actor, manager=True)
        self.client.force_login(actor)
        url = self.url("order_recipe", self.order.pk)
        response = self.client.post(url, {"action": "save",
            "material": [self.rubber.pk], "quantity": ["2.375"]})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(OrderRecipeLine.objects.filter(order=self.order).count(), 1)
        self.order.refresh_from_db()
        custom = self.order.selected_recipe
        self.assertEqual(custom.code, f"ORD-{self.order.pk:06d}")
        self.assertEqual(custom.components.get().quantity, Decimal("2.375"))
        self.assertEqual(self.client.post(self.url("submit_planning", self.order.pk)).status_code, 302)
        self.assertEqual(self.order.requirements.get().quantity, Decimal("19.000"))
        self.assertEqual(RecipeComponent.objects.filter(recipe=custom).count(), 1)

    def test_reject_foreign_duplicate_invalid_and_locked_custom_recipe(self):
        from django.contrib.auth.models import User
        from .models import Membership, OrderRecipeLine
        actor = User.objects.create_user("recipe_admin2")
        Membership.objects.create(company=self.company, user=actor, manager=True)
        self.client.force_login(actor)
        url = self.url("order_recipe", self.order.pk)
        foreign = Material.objects.create(company=self.other, code="X", name="X", kind="raw", unit="kg")
        for materials, quantities in [([foreign.pk], ["1"]), ([self.metal.pk, self.metal.pk], ["1", "2"]),
                                      ([self.metal.pk], ["-1"])]:
            self.client.post(url, {"action": "save", "material": materials, "quantity": quantities})
            self.assertEqual(OrderRecipeLine.objects.filter(order=self.order).count(), 0)
        self.send()
        response = self.client.post(url, {"action": "save", "material": [self.rubber.pk], "quantity": ["1"]})
        self.assertRedirects(response, self.url("order", self.order.pk))
        self.assertEqual(OrderRecipeLine.objects.filter(order=self.order).count(), 0)
