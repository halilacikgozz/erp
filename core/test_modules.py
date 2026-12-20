from decimal import Decimal
from datetime import date

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import (AuditEvent, Company, Membership, ModuleChange, Order, Product, MaterialLot,
                     MaterialAllocation, PurchaseRequest, Receipt)
from .modules import MODULES, active_modules
from .planning import send_to_planning, request_purchase


class CompanyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")
        cls.a = Company.objects.get(name="Özdekan")
        cls.b = Company.objects.get(name="Örnek Ticaret")
        cls.user = User.objects.create_user("sorumlu")
        cls.member = Membership.objects.create(company=cls.a, user=cls.user, manager=True)

    def setUp(self):
        self.client.force_login(self.user)

    def url(self, name, *extra):
        return reverse(name, args=[self.a.pk, *extra])

    def select(self, selected, version=0):
        return self.client.post(self.url("modules"), {"selected": selected, "version": version})

    def test_private_and_no_membership(self):
        self.client.logout()
        for name in ("workspace", "modules", "receiving"):
            self.assertRedirects(self.client.get(self.url(name)), "/giris/?next=" + self.url(name))
        self.client.force_login(User.objects.create_user("atanmamis"))
        self.assertContains(self.client.get("/"), "atanmadınız")
        self.assertEqual(self.client.get(self.url("workspace")).status_code, 404)

    def test_membership_and_settings(self):
        page = self.client.get(self.url("modules"))
        self.assertContains(page, 'name="selected"', count=len(MODULES))
        self.assertNotContains(page, self.b.name)
        self.assertEqual(self.client.get(reverse("modules", args=[self.b.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("create_company"), {"name": "X"}).status_code, 403)
        Membership.objects.filter(pk=self.member.pk).update(manager=False)
        self.assertEqual(self.select([]).status_code, 403)
        self.assertNotContains(self.client.get(self.url("workspace")), "Firma modülleri")

    def test_toggle_all_and_restore(self):
        self.assertRedirects(self.select([]), self.url("modules"))
        self.assertContains(self.client.get("/", follow=True), "Etkin modül yok")
        for m in MODULES.values():
            if m.route:
                self.assertEqual(self.client.get(self.url(m.route)).status_code, 404)
        self.assertEqual(self.client.post(self.url("create"), {}).status_code, 404)
        self.assertRedirects(self.select(list(MODULES), 1), self.url("modules"))
        self.assertContains(self.client.get(self.url("workspace")), "5444")
        self.assertEqual(ModuleChange.objects.filter(actor=self.user).count(), 2)

    def test_stale_settings_or_unknown_module(self):
        self.select(["stock"])
        self.assertContains(self.select(["sales"]), "başka bir oturumda")
        self.assertContains(self.select(["bogus"], 1), "errorlist")
        self.a.refresh_from_db()
        self.assertEqual(self.a.enabled_modules, ["stock"])
        self.assertRedirects(self.client.get(self.url("company_home")), self.url("stock"))

    def test_hidden_technical_fields_preserved(self):
        o = Order.objects.get(company=self.a)
        o.product_size = "100 mm"
        o.save()
        self.select(["sales", "products"])
        self.assertNotContains(self.client.get(self.url("create")), 'name="product_size"')
        self.client.post(self.url("order_details", o.pk), {"details": "İstek", "product_size": "changed"})
        o.refresh_from_db()
        self.assertEqual((o.product_size, o.details), ("100 mm", "İstek"))
        self.assertEqual(self.client.post(self.url("submit_planning", o.pk)).status_code, 404)
        self.assertEqual(self.client.post(self.url("change", o.pk)).status_code, 404)
        self.select(["sales", "products", "technical"], 1)
        self.assertContains(self.client.get(self.url("workspace")), "100 mm")

    def test_disabled_actions_and_isolated_companies(self):
        Membership.objects.create(company=self.b, user=self.user)
        o = Order.objects.get(company=self.a)
        send_to_planning(self.a.pk, o.pk)
        self.select(["planning", "products", "recipes"])
        for action in ("reserve", "purchase", "mold"):
            self.assertEqual(self.client.post(self.url("plan_action", o.pk), {"action": action}).status_code, 404)
        for action in ("lot", "mold"):
            self.assertEqual(self.client.post(self.url("catalog"), {"action": action}).status_code, 404)
        self.assertNotContains(self.client.get(self.url("catalog")), "Kalıp listesi")
        self.assertEqual(self.client.get(self.url("recipes")).status_code, 200)
        page = self.client.get(self.url("planning"))
        self.assertNotContains(page, "Siparişi aç")
        self.assertNotContains(page, "Kalıplar")
        self.assertContains(self.client.get(reverse("workspace", args=[self.b.pk])), "T-100")
        self.assertEqual(self.client.post(reverse("modules", args=[self.b.pk]), {}).status_code, 403)

    def test_new_company_and_customization(self):
        admin = User.objects.create_superuser("admin")
        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse("create_company")).status_code, 200)
        response = self.client.post(reverse("create_company"), {"name": "Yeni Firma", "profile": "trade"})
        firm = Company.objects.get(name="Yeni Firma")
        url = reverse("modules", args=[firm.pk])
        self.assertRedirects(response, url)
        self.assertFalse(firm.order_set.exists())
        self.assertNotIn("molds", active_modules(firm))
        self.client.post(url, {"selected": ["planning", "molds"], "version": 0})
        self.assertEqual(self.client.get(reverse("planning", args=[firm.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("moldshop", args=[firm.pk])).status_code, 200)

    def test_demo_setup_does_not_reset_settings(self):
        self.select(["products", "recipes"])
        call_command("seed_demo")
        self.a.refresh_from_db()
        self.assertEqual(self.a.enabled_modules, ["products", "recipes"])
        self.assertEqual(Product.objects.get(company=self.a).recipe_lines.count(), 1)

    def test_products_and_recipes_can_be_enabled_independently(self):
        self.select(["sales", "products"])
        self.assertEqual(self.client.get(self.url("catalog")).status_code, 200)
        self.assertEqual(self.client.get(self.url("recipes")).status_code, 404)
        self.assertEqual(self.client.post(self.url("create"), {}).status_code, 200)

        self.select(["sales", "recipes"], 1)
        self.assertEqual(self.client.get(self.url("recipes")).status_code, 200)
        self.assertEqual(self.client.get(self.url("catalog")).status_code, 404)
        self.assertEqual(self.client.post(self.url("create"), {}).status_code, 404)

    def test_manager_assigns_user_modules_roles_and_audit_records(self):
        worker = User.objects.create_user("depo-operator")
        response = self.client.post(self.url("members"), {
            "user": worker.pk, "version": "0", "enabled_modules": ["sales", "products"],
            "operator": "on",
        })
        self.assertRedirects(response, self.url("members"))
        membership = Membership.objects.get(company=self.a, user=worker)
        self.assertEqual(membership.enabled_modules, ["sales", "products"])
        self.assertTrue(membership.operator)
        created = AuditEvent.objects.get(route="members", actor=self.user)
        self.assertEqual((created.outcome, created.object_type, created.object_id),
                         ("completed", "Membership", str(membership.pk)))

        self.client.force_login(worker)
        self.assertEqual(self.client.get(self.url("catalog")).status_code, 200)
        self.assertEqual(self.client.get(self.url("recipes")).status_code, 404)
        self.assertEqual(self.client.get(self.url("jobs")).status_code, 404)
        self.assertEqual(self.client.get(self.url("members")).status_code, 403)

        self.client.force_login(self.user)
        response = self.client.post(self.url("member_access", membership.pk), {
            "version": str(membership.module_version), "enabled_modules": ["sales", "recipes"],
            "operator": "on",
        })
        self.assertRedirects(response, self.url("members"))
        membership.refresh_from_db()
        self.assertEqual(membership.enabled_modules, ["sales", "recipes"])
        self.assertEqual(AuditEvent.objects.filter(route="member_access", actor=self.user,
                                                   outcome="completed").count(), 1)
        self.assertContains(self.client.get(self.url("audit_log")), "depo-operator")

        self.client.force_login(worker)
        self.assertEqual(self.client.get(self.url("catalog")).status_code, 404)
        self.assertEqual(self.client.get(self.url("recipes")).status_code, 200)


class ReceiptTests(TestCase):
    def setUp(self):
        call_command("seed_demo")
        self.order = Order.objects.get(number="5444")
        cid = self.order.company_id
        self.actor = User.objects.create_user("kontrol")
        self.member = Membership.objects.create(company_id=cid, user=self.actor, inspector=True,
                                                receiver=True, purchase_approver=True)
        self.client.force_login(self.actor)
        send_to_planning(cid, self.order.pk)
        self.req = self.order.requirements.get()
        self.assertEqual(self.req.quantity, 64)
        request_purchase(cid, self.order.pk, self.req.pk, date(2026, 12, 1))
        self.purchase = self.req.purchase
        self.client.post(reverse("purchase_action", args=[cid, self.purchase.pk]), {"supplier": "Firma"})
        self.queue = reverse("receiving", args=[cid])
        self.delivery = reverse("deliver", args=[cid, self.purchase.pk])

    def deliver(self, qty, ref="01"):
        return self.client.post(self.delivery, {"reference": ref, "quantity": qty, "lot_code": "L"+ref})

    def inspect(self, qty, reason=""):
        return self.client.post(reverse("inspect", args=[self.order.company_id, Receipt.objects.latest("pk").pk]),
                                {"accepted": qty, "reason": reason})

    def test_partial_rejection_replacement_and_replay(self):
        self.assertRedirects(self.deliver("40.5"), self.queue)
        self.assertFalse(MaterialLot.objects.exists())
        self.assertContains(self.deliver(2), "daha önce")
        self.assertContains(self.deliver(24, "02"), "aşıyor")
        self.assertContains(self.inspect(41), "aşıyor")
        self.assertContains(self.inspect(40), "gerekçe")
        self.assertRedirects(self.inspect(40, "Hasar"), self.queue)
        self.assertContains(self.inspect(40), "zaten sonuçlandı")
        self.assertEqual(self.req.shortage, 24)
        self.assertEqual(Receipt.objects.get().rejected, Decimal("0.5"))
        self.deliver(24, "02")
        self.inspect(24)
        self.purchase.refresh_from_db()
        self.assertEqual(self.purchase.status, "received")
        self.assertEqual(self.req.shortage, 0)
        self.assertEqual(MaterialAllocation.objects.count(), 2)
        self.assertFalse(MaterialLot.objects.exclude(available=0).exists())
        self.assertEqual(self.order.product.stock.available, 160)

    def test_full_rejection_creates_no_stock(self):
        self.deliver(64)
        self.inspect(0, "Yanlış malzeme")
        self.assertFalse(MaterialLot.objects.exists())
        self.assertRedirects(self.deliver(64, "02"), self.queue)
        self.assertEqual(self.req.shortage, 64)

    def test_inspection_permission_and_module_guards(self):
        self.deliver(1)
        Membership.objects.filter(pk=self.member.pk).update(inspector=False, manager=True)
        self.assertEqual(self.inspect(1).status_code, 403)
        Company.objects.filter(pk=self.order.company_id).update(enabled_modules=["receiving"])
        self.assertEqual(self.deliver(1, "02").status_code, 404)
        self.assertContains(self.client.get(self.queue), "modüllerini açın")
        self.assertFalse(MaterialAllocation.objects.exists())

    def test_foreign_delivery(self):
        other = Company.objects.get(name="Örnek Ticaret")
        other.enabled_modules = list(MODULES)
        other.save()
        Membership.objects.create(company=other, user=self.actor, inspector=True, receiver=True)
        url = reverse("deliver", args=[other.pk, self.purchase.pk])
        self.assertEqual(self.client.post(url, {}).status_code, 404)
        self.assertFalse(Receipt.objects.exists())
