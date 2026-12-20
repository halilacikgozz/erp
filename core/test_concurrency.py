from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connections
from django.test import Client, TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse

from .models import MaterialAllocation, Membership, Order, PurchaseRequest, Receipt
from .planning import send_to_planning, request_purchase


@skipUnlessDBFeature("has_select_for_update")
class ReceiptConcurrencyTests(TransactionTestCase):
    def test_simultaneous_receipt_and_quality_decision(self):
        call_command("seed_demo")
        order = Order.objects.get(number="5444")
        cid = order.company_id
        send_to_planning(cid, order.pk)
        requirement = order.requirements.get()
        request_purchase(cid, order.pk, requirement.pk, order.due)
        purchase = requirement.purchase
        purchase.status = "ordered"
        purchase.supplier = "Sac tedarikçisi"
        purchase.save()
        clients = []
        for name in ["bir", "iki"]:
            user = User.objects.create_user(name)
            Membership.objects.create(company_id=cid, user=user, inspector=True, receiver=True)
            client = Client()
            client.force_login(user)
            clients.append(client)

        def simultaneous(url, data):
            barrier = Barrier(2, timeout=10)

            def submit(client):
                try:
                    barrier.wait()
                    return client.post(url, data).status_code
                finally:
                    connections.close_all()

            with ThreadPoolExecutor(2) as pool:
                self.assertEqual(sorted(pool.map(submit, clients)), [200, 302])

        simultaneous(reverse("deliver", args=[cid, purchase.pk]),
                     {"reference": "A1", "lot_code": "L1", "quantity": "64"})
        receipt = Receipt.objects.get()
        simultaneous(reverse("inspect", args=[cid, receipt.pk]), {"accepted": "64"})
        self.assertEqual(MaterialAllocation.objects.get().quantity, 64)
        self.assertEqual(requirement.shortage, 0)
        self.assertEqual(PurchaseRequest.objects.get().status, "received")

    def test_same_allocation_released_only_once(self):
        from .models import MaterialLot, ReservationRelease
        from .planning import reserve, release_reservation
        call_command("seed_demo")
        order = Order.objects.get(number="5444")
        cid = order.company_id
        send_to_planning(cid, order.pk)
        req = order.requirements.get()
        lot = MaterialLot.objects.create(material=req.material, code="R1", available=100)
        reserve(cid, order.pk, req.pk, lot.pk, "60")
        allocation = req.allocations.get()
        users = [User.objects.create_user(name) for name in ("manager1", "manager2")]
        for actor in users:
            Membership.objects.create(company_id=cid, user=actor, manager=True)
        barrier = Barrier(2, timeout=10)

        def submit(actor):
            try:
                barrier.wait()
                release_reservation(cid, order.pk, allocation.pk, actor, "Lot değişikliği")
                return "ok"
            except ValueError as exc:
                return str(exc)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(submit, users), ["ok", "Rezervasyon daha önce geri alındı."])
        lot.refresh_from_db()
        self.assertEqual(lot.available, 100)
        self.assertEqual(ReservationRelease.objects.count(), 1)
        self.assertEqual(req.shortage, 64)

    def test_concurrent_work_order_issue(self):
        from .models import MaterialLot, WorkOrder
        from .planning import reserve
        call_command("seed_demo")
        order = Order.objects.get(number="5444")
        cid = order.company_id
        send_to_planning(cid, order.pk)
        req = order.requirements.get()
        lot = MaterialLot.objects.create(material=req.material, code="W1", available=64)
        reserve(cid, order.pk, req.pk, lot.pk, "64")
        barrier = Barrier(2, timeout=10)
        clients = []
        for name in ("plan1", "plan2"):
            actor = User.objects.create_user(name)
            Membership.objects.create(company_id=cid, user=actor, manager=True)
            client = Client()
            client.force_login(actor)
            clients.append(client)

        def submit(client):
            try:
                barrier.wait()
                return client.post(reverse("plan_action", args=[cid, order.pk]),
                                   dict(action="issue", center="Pres", responsible="Ekip",
                                        deadline=order.due)).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(submit, clients)), [200, 302])
        self.assertEqual(WorkOrder.objects.filter(order=order).count(), 1)

    def test_simultaneous_shift_record(self):
        from .test_production import prepare, shift_data
        from .models import Shift
        job = prepare()
        cid = job.order.company_id
        users = [job.actor, User.objects.create_user("operator2")]
        Membership.objects.create(company_id=cid, user=users[1], operator=True)
        clients = [Client(), Client()]
        for client, user in zip(clients, users):
            client.force_login(user)
        barrier = Barrier(2, timeout=10)
        data = shift_data(4)

        def submit(client):
            try:
                barrier.wait()
                return client.post(reverse("shift_record", args=[cid, job.pk]), data).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(submit, clients)), [200, 302])
        self.assertEqual(Shift.objects.count(), 1)
        job.order.refresh_from_db()
        self.assertEqual(job.order.produced, 4)
        self.assertEqual(job.order.requirements.get(material__unit="adet").consumed, 32)

    def test_concurrent_center_bookings(self):
        from .models import CapacitySlot
        from .test_capacity import fixture
        a, b = fixture()
        cid = a.order.company_id
        users = [a.actor, User.objects.create_user("planner2")]
        Membership.objects.create(company_id=cid, user=users[1], manager=True)
        clients = [Client(), Client()]
        for client, user in zip(clients, users):
            client.force_login(user)
        barrier = Barrier(2, timeout=10)

        def submit(pair):
            client, job = pair
            try:
                barrier.wait()
                return client.post(reverse("book_slot", args=[cid, job.pk]), {
                    "action": "book", "starts": "2026-12-02T09:00", "ends": "2026-12-02T11:00"
                }, follow=True).content.decode()
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            responses = list(pool.map(submit, zip(clients, [a, b])))
        self.assertEqual(sum("için ayrılmış" in r for r in responses), 1)
        self.assertEqual(CapacitySlot.objects.count(), 1)

    def test_concurrent_approval_never_exceeds_shift(self):
        from .test_production import prepare, shift_data
        from .models import Shift, ShiftEvent
        job = prepare()
        cid = job.order.company_id
        client = Client()
        client.force_login(job.actor)
        client.post(reverse("shift_record", args=[cid, job.pk]), shift_data(4))
        shift = Shift.objects.get()
        clients = [Client(), Client()]
        for client, name in zip(clients, ("qa1", "qa2")):
            user = User.objects.create_user(name)
            Membership.objects.create(company_id=cid, user=user, final_inspector=True)
            client.force_login(user)
        barrier = Barrier(2, timeout=10)

        def submit(pair):
            c, n = pair
            try:
                barrier.wait()
                return c.post(reverse("shift_approve", args=[cid, job.pk, shift.pk]),
                              {"token": __import__("uuid").uuid4(), "reference": n, "quantity": 3}).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(submit, zip(clients, ("A", "B")))), [302, 302])
        shift.refresh_from_db()
        job.order.refresh_from_db()
        self.assertEqual(shift.approved, job.order.approved)
        self.assertIn(shift.approved, (3, 4))
        self.assertLessEqual(shift.approved, shift.quantity)
        self.assertEqual(ShiftEvent.objects.filter(kind="approve").count(), 1)
