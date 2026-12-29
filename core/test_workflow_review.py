from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils.timezone import localdate

from .models import (Company, Material, MaterialLot, Membership, Order, Product, ProductRecipe,
                     Recipe, RecipeComponent, LabSample, MixInput)
from .planning import send_to_planning
from .recipe_rules import amount_for


class WorkflowReview(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Kontrol", manufacturing=True)
        self.user = User.objects.create_user("kontrol")
        self.member = Membership.objects.create(company=self.company, user=self.user, manager=True, inspector=True)
        self.client.force_login(self.user)
        self.mat = Material.objects.create(company=self.company, code="K", name="Kauçuk", unit="kg", kind="raw")
        self.product = Product.objects.create(company=self.company, name="Mesnet")
        self.recipe = Recipe.objects.create(company=self.company, name="Kart", code="R", state="active")
        self.line = RecipeComponent.objects.create(recipe=self.recipe, material=self.mat, quantity=Decimal("1"))
        ProductRecipe.objects.create(product=self.product, recipe=self.recipe)
        self.order = Order.objects.create(company=self.company, product=self.product, selected_recipe=self.recipe,
                                          customer="M", number="Q", quantity=1, due=localdate())

    def post(self, route, *ids, **data):
        return self.client.post(reverse(route, args=[self.company.pk, *ids]), data)

    def test_dates_rounding_and_atomic_plan(self):
        self.assertEqual(amount_for(self.line, 1, 3), Decimal("0.333"))
        self.line.scrap_percent = Decimal("10")
        self.assertEqual(amount_for(self.line, 1, 3), Decimal("0.367"))
        self.recipe.effective_until = localdate() - timedelta(days=1)
        self.recipe.save()
        with self.assertRaisesMessage(ValueError, "termininde"):
            send_to_planning(self.company.pk, self.order.pk)
        self.recipe.effective_until = None
        self.recipe.output_quantity = 10
        self.recipe.save()
        self.line.quantity = Decimal("0.001")
        self.line.save()
        self.assertContains(self.post("submit_planning", self.order.pk), "0,001")
        self.assertFalse(self.order.requirements.exists())

    def test_missing_default_keeps_private_recipe(self):
        self.post("order_recipe", self.order.pk, action="save", material=[self.mat.pk], quantity=["3"])
        self.order.refresh_from_db()
        revision = self.order.selected_recipe_id
        self.post("order_recipe", self.order.pk, action="use_product")
        self.order.refresh_from_db()
        self.assertEqual(self.order.selected_recipe_id, revision)
        self.assertEqual(self.order.recipe_lines.get().quantity, 3)

    def test_stock_form_replay_and_duplicate_code(self):
        payload = dict(action="lot", material=self.mat.pk, available=10, code="L", submission=uuid4())
        for _ in range(2):
            self.post("stock", **payload)
        self.assertEqual(self.mat.lots.get().available, 10)
        self.assertContains(self.post("stock", action="material", name="Yeni", code="K",
                                      kind="raw", unit="kg"), "zaten kullanılıyor")

    def test_closing_purchase_requires_pending_delivery_decision(self):
        send_to_planning(self.company.pk, self.order.pk)
        req = self.order.requirements.get()
        self.post("plan_action", self.order.pk, action="purchase", requirement=req.pk, deadline=localdate())
        purchase = req.purchase
        self.post("purchase_action", purchase.pk, supplier="A")
        self.post("deliver", purchase.pk, reference="D", lot_code="L", quantity=1)
        self.post("purchase_action", purchase.pk, action="close", reason="İptal")
        purchase.refresh_from_db()
        self.assertEqual(purchase.status, "ordered")
        self.post("inspect", purchase.receipts.get().pk, accepted=0, reason="Hasar")
        self.post("purchase_action", purchase.pk, action="close", reason="Onaylı iptal")
        lot = self.mat.lots.create(code="Mevcut", available=1)
        self.post("plan_action", self.order.pk, action="reserve", requirement=req.pk, lot=lot.pk, quantity=1)
        self.assertEqual(req.shortage, 0)

    def test_legacy_roles_and_independent_recipe(self):
        from .models import Lot
        self.product.stock = Lot.objects.create(company=self.company, code="L", item="Eski", available=60)
        self.product.save()
        self.member.manager = False
        self.member.save()
        for action in ("start", "produce", "approve", "ship"):
            response = self.post("change", self.order.pk, action=action, token=uuid4(), qty=1)
            self.assertEqual(response.status_code, 403)
        self.member.stock_manager = True
        self.member.save()
        self.post("change", self.order.pk, action="start", token=uuid4(), qty=1)
        self.order.refresh_from_db()
        self.assertFalse(self.order.started)

    def test_mass_imbalance_cannot_create_stock(self):
        self.recipe.kind = "formula"
        self.recipe.output_quantity = 10
        self.recipe.output_unit = "kg"
        self.recipe.save()
        output = Material.objects.create(company=self.company, code="H", name="Hamur", unit="kg", kind="semi")
        raw = MaterialLot.objects.create(material=self.mat, code="X", available=1)
        response = self.post("laboratory", action="mix", token=uuid4(), formula=self.recipe.pk,
                             material=output.pk, batch=10, quantity="0.1", date=localdate(),
                             **{str(self.line.pk): raw.pk})
        self.assertContains(response, "baz çıktı ağırlığıyla")
        self.assertFalse(MixInput.objects.exists())
        raw.refresh_from_db()
        self.assertEqual(raw.available, 1)

    def test_physical_limits_and_future_sample(self):
        self.post("laboratory", action="limit", subject=f"material:{self.mat.pk}",
                  name="Sertlik", minimum=50, maximum=70)
        for day in (localdate()+timedelta(days=1), localdate()):
            self.post("laboratory", action="sample", material=self.mat.pk, rubber="on", quantity=1, collected_at=day)
        sample = LabSample.objects.get()
        for value, count in [(120, 0), (71, 0), (65, 4)]:
            self.post("laboratory", action="stage", stage=1, sample=sample.pk, date=localdate(),
                      outcome="pass", value0=value, value1=300, value2=12, value3="1,25")
            self.assertEqual(sample.results.count(), count)
        self.assertIn("70", sample.results.get(test_name="Sertlik").acceptance_criteria)
