from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Company, Membership, Order
from .order_schema import OrderSchema


class ColumnTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")
        cls.company = Company.objects.get(name="Özdekan")
        cls.user = User.objects.create_user("editor")
        Membership.objects.create(company=cls.company, user=cls.user, manager=True)
        cls.order = Order.objects.get(company=cls.company, number="5444")

    def setUp(self):
        self.client.force_login(self.user)

    def url(self, name, *args):
        return reverse(name, args=[self.company.pk, *args])

    def configure(self, action, **values):
        schema = OrderSchema(self.company)
        data = dict(action=action, version=schema.version, modules=self.company.module_version)
        data.update(values)
        return self.client.post(self.url("order_columns"), data)

    def add(self, label, kind="text"):
        result = self.configure("add", label=label, kind=kind, options="A\nB")
        self.assertEqual(result.status_code, 302)
        return OrderSchema(self.company).columns[-1]["key"]

    def test_required_and_archive(self):
        key = self.add("Sınıf", "choice")
        schema = OrderSchema(self.company)
        post = {"key": list(schema.active), "required_" + key: "on"}
        for k, c in schema.active.items():
            post["label_" + k] = c["label"]
            if c["entry"]:
                post["entry_" + k] = "on"
            if c["listed"]:
                post["list_" + k] = "on"
        self.assertEqual(self.configure("save", **post).status_code, 302)
        version = OrderSchema(self.company).version
        self.assertContains(self.client.post(self.url("submit_planning", self.order.pk)), "Sınıf")
        details = self.url("order_details", self.order.pk)
        for data in ({}, {key: "C"}, {key: "B", "layout_version": "0-0"}):
            self.assertEqual(self.client.post(details, data).status_code, 200)
        self.assertEqual(self.client.post(details, {key: "B"}).status_code, 302)
        self.assertEqual(self.configure("defaults").status_code, 302)
        self.assertNotContains(self.client.get(self.url("create")), "Sınıf")
        self.client.post(details, {key: "A"})
        self.order.refresh_from_db()
        self.assertEqual(self.order.custom_values[key], "B")
        self.assertEqual(self.configure("restore", revision=version).status_code, 302)
        self.assertContains(self.client.get(self.url("order", self.order.pk)), 'value="B" selected')

    def test_personal_scope_and_export(self):
        key = self.add("Referans")
        self.order.custom_values = {key: "=123"}
        self.order.save()
        url = self.url("order_personal")
        self.assertContains(self.client.get(url), "Referans")
        self.assertEqual(self.client.post(url, {"column": [key, "number"]}).status_code, 302)
        def export():
            return self.client.get(self.url("workspace"), {"export": "csv", "q": "123"}).content.decode("utf-8-sig")
        self.assertEqual(export().splitlines(), ["Referans;Sipariş no", "'=123;5444"])
        other = User.objects.create_user("worker")
        Membership.objects.create(company=self.company, user=other)
        self.client.force_login(other)
        self.assertIn("Müşteri", export())
        self.assertEqual(self.client.get(self.url("order_columns")).status_code, 403)
        self.assertEqual(self.configure("defaults").status_code, 403)
        self.assertNotIn(key, OrderSchema(Company.objects.get(name="Örnek Ticaret")).active)

    def test_typed_create_and_sort(self):
        amount = self.add("Fiyat", "decimal")
        day = self.add("Onay tarihi", "date")
        for n in ("11", "2"):
            data = dict(product=self.order.product_id, number="D"+n, customer="Test", quantity=5, due="2027-02-01")
            data.update({amount: n+",25", day: "2027-01-03"})
            self.assertEqual(self.client.post(self.url("create"), data).status_code, 302)
        response = self.client.get(self.url("workspace"), {"sort": amount, "start": "2027-02-01", "q": "Test"})
        self.assertContains(response, "03.01.2027")
        self.assertLess(response.content.index(b"D2"), response.content.index(b"D11"))
        self.assertContains(response, "2,25")

    def test_conflicts(self):
        self.add("Referans")
        self.assertContains(self.configure("defaults", version=0), "Ayarlar değişti")
        self.assertContains(self.configure("add", label="Referans", kind="integer"), "farklı olmalı")
        self.assertContains(self.configure("save", key=["number"]), "Alan listesi değişti")
        self.assertContains(self.client.post(self.url("order_personal"), {"column": "unknown"}), "geçerli")

    def test_independent_operation_lists(self):
        for screen, keys, heading in [("stock", ["code", "kind"], "Malzeme kodu"),
                                      ("jobs", ["pending", "due"], "Kalite bekleyen")]:
            url = self.url(screen + "_personal")
            self.assertContains(self.client.get(url), heading)
            self.assertContains(self.client.post(url, {"column": ["customer"]}), "geçerli")
            self.assertRedirects(self.client.post(url, {"column": keys}), self.url(screen))
            self.assertContains(self.client.get(self.url(screen)), heading)
        self.assertContains(self.client.get(self.url("stock")), "Malzeme kodu")
        self.assertContains(self.client.get(self.url("workspace")), "Müşteri")
        self.client.post(self.url("stock_personal"), {"action": "reset"})
        self.assertNotContains(self.client.get(self.url("stock")), "Malzeme kodu")
