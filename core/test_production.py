from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils.timezone import localdate

from .inventory import planning_lots
from .models import (Order, Membership, Material, MaterialLot, MaterialRequirement, MaterialUse, ProductionCorrection,
                     Shift, ShiftEvent, WorkOrder)
from .planning import reserve, send_to_planning


def prepare():
    call_command("seed_demo")
    order = Order.objects.get(number="5444")
    cid = order.company_id
    actor = User.objects.create_user("usta")
    Membership.objects.create(company_id=cid, user=actor, manager=True, operator=True,
                              final_inspector=True, dispatcher=True)
    send_to_planning(cid, order.pk)
    req = order.requirements.get()
    lot = MaterialLot.objects.create(material=req.material, code="S1", available=70)
    reserve(cid, order.pk, req.pk, lot.pk, "64")
    rubber = Material.objects.create(company_id=cid, code="H1", name="Hamur", unit="kg", kind="raw")
    extra = MaterialRequirement.objects.create(order=order, material=rubber, quantity=Decimal("2.501"))
    for code, qty in [("A", "1"), ("B", "1.501")]:
        source = MaterialLot.objects.create(material=rubber, code=code, available=2)
        reserve(cid, order.pk, extra.pk, source.pk, qty)
    return WorkOrder.objects.create(order=order, target=8, deadline=order.due, actor=actor,
                                    center="Pres 7", responsible="Emre")


def shift_data(qty):
    return dict(token=uuid4(), day=localdate(), period="Gündüz", worker="Ali", minutes=120, quantity=qty)


class ProductionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.job = prepare()
        cls.order = cls.job.order
        cls.cid = cls.order.company_id
        cls.req = cls.order.requirements.get(material__unit="adet")
        cls.lot = MaterialLot.objects.get(code="S1")

    def setUp(self):
        self.client.force_login(self.job.actor)
        self.post = self.url("shift_record")

    def url(self, name, *args):
        return reverse(name, args=[self.cid, self.job.pk, *args])

    def event(self, kind, shift, qty, ref):
        return self.client.post(self.url("shift_" + kind, shift.pk),
                                dict(token=uuid4(), reference=ref, quantity=qty), follow=True)

    def test_two_shifts_units_scrap_and_balances(self):
        data = shift_data(3)
        key = str(self.req.pk)
        data.update({"lot_" + key: self.lot.pk, "scrap_" + key: 2, "reason_" + key: "Kesim"})
        self.assertEqual(self.client.post(self.post, data).status_code, 302)
        self.assertContains(self.client.post(self.post, data), "daha önce")
        self.assertEqual(Shift.objects.count(), 1)
        lot = planning_lots(self.cid).get(pk=self.lot.pk)
        self.assertEqual((lot.available, lot.held, lot.used), (4, 40, 24))
        self.assertEqual(MaterialUse.objects.get(scrap=True).quantity, 2)
        self.assertEqual(self.req.shortage, 0)
        self.assertEqual(self.req.held, 40)
        self.assertContains(self.client.post(self.post, shift_data(6)), "hedefini aşıyor")
        self.assertEqual(self.client.post(self.post, shift_data(5)).status_code, 302)
        rubber = MaterialUse.objects.filter(lot__material__unit="kg")
        self.assertEqual(sum(row.quantity for row in rubber), Decimal("2.501"))
        self.assertEqual(rubber.count(), 3)
        self.assertFalse(planning_lots(self.cid).filter(held__gt=0).exists())
        self.assertContains(self.client.get(self.url("work_order")), "Kesim")
        self.assertContains(self.client.post(self.url("cancel_work_order"), {"reason": "test"}, follow=True),
                            "iptal edilemez")

    def test_short_scrap_rolls_back_all_materials(self):
        req = self.order.requirements.get(material__unit="kg")
        key = str(req.pk)
        data = shift_data(3)
        data.update({"lot_" + key: MaterialLot.objects.get(code="A").pk, "scrap_" + key: "1.001",
                     "reason_" + key: "Kesim"})
        self.assertContains(self.client.post(self.post, data), "stok fireyi karşılamıyor")
        self.assertFalse(MaterialUse.objects.exists())
        self.assertFalse(Shift.objects.exists())
        self.assertEqual(self.req.consumed, 0)
        self.order.refresh_from_db()
        self.assertFalse(self.order.started)
        data["lot_" + key] = self.lot.pk
        self.assertEqual(self.client.post(self.post, data).status_code, 200)
        self.assertFalse(Shift.objects.exists())

    def test_inspect_partial_ship_and_duplicate_document(self):
        self.client.post(self.post, shift_data(8))
        shift = Shift.objects.get()
        self.assertContains(self.event("ship", shift, 1, "S"), "Yalnızca onaylı")
        self.event("approve", shift, 5, "A")
        self.assertContains(self.event("approve", shift, 1, "A"), "daha önce")
        self.assertContains(self.event("approve", shift, 4, "B"), "aşıyor")
        self.assertContains(self.event("ship", shift, 6, "S"), "Yalnızca onaylı")
        self.event("ship", shift, 2, "S")
        self.event("approve", shift, 3, "B")
        self.assertContains(self.event("ship", shift, 6, "T"), "Tamamlandı")
        self.order.refresh_from_db()
        self.assertEqual((self.order.produced, self.order.approved, self.order.shipped), (8, 8, 8))
        self.assertEqual(ShiftEvent.objects.count(), 4)

    def test_isolation_and_roles(self):
        self.client.post(self.post, shift_data(1))
        shift = Shift.objects.get()
        other = Order.objects.get(number="T-100").company
        other.enabled_modules = ["jobs", "stock"]
        other.save()
        Membership.objects.create(company=other, user=self.job.actor, operator=True)
        foreign = reverse("shift_record", args=[other.pk, self.job.pk])
        self.assertEqual(self.client.post(foreign, shift_data(1)).status_code, 404)
        Membership.objects.filter(company_id=self.cid).update(
            operator=False, final_inspector=False, dispatcher=False, inspector=True)
        self.assertEqual(self.client.post(self.post, shift_data(1)).status_code, 403)
        for kind in ["approve", "ship"]:
            self.assertEqual(self.event(kind, shift, 1, "A").status_code, 403)
        self.assertFalse(ShiftEvent.objects.exists())

    def test_invalid_and_cancelled(self):
        for data in [dict(day=localdate() + timedelta(days=1)), dict(minutes=1441), dict(quantity=0)]:
            self.assertEqual(self.client.post(self.post, shift_data(1) | data).status_code, 200)
        self.client.post(self.url("cancel_work_order"), {"reason": "İptal"})
        self.client.post(self.post, shift_data(2))
        self.assertFalse(Shift.objects.exists())

    def test_shift_register_filters_selection_and_units(self):
        data = shift_data(3)
        key = str(self.req.pk)
        data.update({"lot_" + key: self.lot.pk, "scrap_" + key: 2, "reason_" + key: "Kesim"})
        self.client.post(self.post, data)
        self.client.post(self.post, shift_data(5) | {"period": "Gece"})
        url = reverse("shifts", args=[self.cid])
        result = self.client.get(url, {"period": "Gündüz", "center": "Pres"})
        self.assertContains(result, "Hamur")
        self.assertEqual(result.context["quantity_total"], 3)
        self.assertEqual(result.context["minutes_total"], 120)
        rows = {m["lot__material__unit"]: m for m in result.context["materials"]}
        self.assertEqual(rows["adet"]["total"], 26)
        self.assertEqual(rows["kg"]["total"], Decimal("0.938"))
        prefs = reverse("shift_personal", args=[self.cid])
        self.assertRedirects(self.client.post(prefs, {"column": ["worker", "minutes"]}), url)
        exported = self.client.get(url, {"export": "csv", "period": "Gece"}).content.decode("utf-8-sig")
        self.assertEqual(exported.splitlines(), ["Personel;Dakika", "Ali;120"])
        self.assertContains(self.client.get(url, {"q": "yok"}), "bildirimi bulunamadı")

    def test_reject_rework_and_reapprove_ship(self):
        self.client.post(self.post, shift_data(8))
        shift = Shift.objects.get()
        self.event("approve", shift, 8, "K1")
        self.event("ship", shift, 5, "S1")
        url = self.url("reject_output", shift.pk)
        token = uuid4()
        response = self.client.post(url, {"token": token, "quantity": 2, "reason": "Kusur"})
        self.assertRedirects(response, self.url("work_order"))
        self.order.refresh_from_db()
        shift.refresh_from_db()
        self.assertEqual((self.order.produced, self.order.approved, self.order.shipped), (6, 6, 5))
        self.assertEqual((shift.quantity, shift.approved, shift.rejected, shift.shipped), (8, 6, 2, 5))
        self.client.post(url, {"token": uuid4(), "quantity": 2, "reason": "Kusur"})
        self.assertEqual(ProductionCorrection.objects.count(), 1)
        self.event("ship", shift, 1, "S2")
        self.assertEqual(ShiftEvent.objects.filter(kind="ship", shift=shift).count(), 2)
        self.assertContains(self.client.post(self.post, shift_data(2)), "ek serbest stok")
        self.assertEqual(Shift.objects.count(), 1)
        self.lot.refresh_from_db()
        self.assertEqual(self.lot.available, 6)
        MaterialLot.objects.create(material=self.req.material, code="Ek", available=10)
        self.client.post(self.post, shift_data(2))
        rework = Shift.objects.order_by("-pk").first()
        self.assertEqual(sum(u.quantity for u in rework.uses.filter(requirement=self.req)), 16)
        self.assertEqual(sum(u.quantity for u in rework.uses.exclude(requirement=self.req)), Decimal("0.625"))
        self.event("approve", rework, 2, "K2")
        self.event("ship", shift, 1, "S2")
        self.event("ship", rework, 2, "S3")
        self.order.refresh_from_db()
        self.assertEqual((self.order.produced, self.order.approved, self.order.shipped), (8, 8, 8))
        self.assertEqual(ProductionCorrection.objects.count(), 1)

    def test_shipment_reversal_restores_ship_ready_quantity(self):
        self.client.post(self.post, shift_data(8))
        shift = Shift.objects.get()
        self.event("approve", shift, 8, "K1")
        self.event("ship", shift, 5, "S1")
        shipment = shift.events.get(kind="ship")
        token = uuid4()
        url = self.url("reverse_shipment", shift.pk)
        self.client.post(url, {"token": token, "event": shipment.pk, "quantity": 2, "reason": "Belge hatası"})
        self.assertContains(self.client.get(self.url("work_order")), "Sevk iptali · 2")
        shift.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual((shift.shipped, self.order.shipped), (3, 3))
        self.assertEqual(shift.events.get(kind="ship").quantity, 5)
        self.assertEqual(shift.events.get(kind="ship").net_quantity, 3)
        self.assertEqual(shift.ready, 5)
        self.client.post(url, {"token": uuid4(), "event": shipment.pk, "quantity": 9, "reason": "Hata"})
        shift.refresh_from_db()
        self.assertEqual(shift.shipped, 3)
        self.assertEqual(ProductionCorrection.objects.count(), 1)

    def test_full_reverse_and_approve_after_pending_rejection(self):
        self.client.post(self.post, shift_data(8))
        shift = Shift.objects.get()
        self.client.post(self.url("reject_output", shift.pk), {
            "source": "pending", "quantity": 1, "reason": "Kusur", "token": uuid4()})
        self.event("approve", shift, 7, "A")
        self.event("ship", shift, 7, "B")
        event = shift.events.get(kind="ship")
        for qty in (2, 5, 1):
            self.client.post(self.url("reverse_shipment", shift.pk), {
                "event": event.pk, "quantity": qty, "reason": "İptal", "token": uuid4()})
        self.order.refresh_from_db()
        shift.refresh_from_db()
        self.assertEqual((shift.pending, shift.rejected, shift.ready, self.order.shipped), (0, 1, 7, 0))
        self.assertEqual((event.net_quantity, event.quantity), (0, 7))
        self.assertEqual(ProductionCorrection.objects.filter(kind="reverse").count(), 2)

    def test_duplicate_rejection_and_roles(self):
        self.client.post(self.post, shift_data(4))
        shift = Shift.objects.get()
        self.event("approve", shift, 4, "K")
        url = self.url("reject_output", shift.pk)
        token = uuid4()
        data = {"token": token, "quantity": 2, "reason": "Hatalı"}
        self.client.post(url, data)
        self.client.post(url, data)
        self.assertEqual(ProductionCorrection.objects.count(), 1)
        self.order.refresh_from_db()
        self.assertEqual(self.order.produced, 2)
        self.assertEqual(self.order.approved, 2)
        self.client.logout()
        outsider = User.objects.create_user("başka")
        Membership.objects.create(company_id=self.cid, user=outsider)
        self.client.force_login(outsider)
        self.assertEqual(self.client.post(url, {"token": uuid4(), "quantity": 1, "reason": "ret"}).status_code, 403)

    def test_rejection_returns_quantity_for_rework(self):
        self.client.post(self.post, shift_data(8))
        shift = Shift.objects.get()
        self.event("approve", shift, 8, "K")
        self.client.post(self.url("reject_output", shift.pk),
                         {"token": uuid4(), "quantity": 2, "reason": "Balon"})
        self.order.refresh_from_db()
        self.assertEqual(self.order.to_make, 2)
        MaterialLot.objects.create(material=self.req.material, code="Ek", available=10)
        for _ in range(2):
            self.assertEqual(self.client.post(self.post, shift_data(1)).status_code, 302)
        self.assertEqual(Shift.objects.count(), 3)
        self.assertEqual(sum(u.quantity for u in MaterialUse.objects.filter(requirement=self.req)), 80)
        self.order.refresh_from_db()
        self.assertEqual(self.order.produced, 8)
