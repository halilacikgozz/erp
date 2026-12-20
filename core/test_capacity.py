from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import CapacitySlot, Membership, Mold, MoldRequirement, Order, WorkOrder


def fixture():
    call_command("seed_demo")
    first = Order.objects.get(number="5444")
    second = Order.objects.create(company=first.company, number="5445", quantity=3,
                                  product=first.product, customer="B", due=first.due, stage="planning")
    first.stage = "planning"
    first.save()
    actor = User.objects.create_user("planner")
    Membership.objects.create(user=actor, company=first.company, manager=True)
    return [WorkOrder.objects.create(order=order, actor=actor, center=center, target=order.quantity,
                                     deadline=order.due, responsible="Ekip")
            for order, center in [(first, "Pres 7"), (second, "PRES  7")]]


class CapacityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a, cls.b = fixture()
        cls.cid = cls.a.order.company_id

    def setUp(self):
        self.client.force_login(self.a.actor)

    def book(self, job, start="01T08:00", end="01T10:00"):
        return self.client.post(reverse("book_slot", args=[self.cid, job.pk]), dict(
            action="book", starts="2026-12-" + start, ends="2026-12-" + end), follow=True)

    def test_center_adjacent_ranges_and_cancellation(self):
        self.assertContains(self.book(self.a), "Kapasite planı güncellendi")
        self.assertContains(self.book(self.b), "için ayrılmış")
        self.book(self.b, "01T10:00", "01T11:00")
        self.assertEqual(CapacitySlot.objects.count(), 2)
        self.client.post(reverse("book_slot", args=[self.cid, self.a.pk]),
                         dict(action="remove", slot=self.a.slots.get().pk, reason="Tarih"))
        self.book(self.a)
        self.assertEqual(CapacitySlot.objects.count(), 3)
        self.assertEqual(CapacitySlot.objects.filter(cancelled_at=None).count(), 2)

    def test_mold_on_different_center(self):
        mold = Mold.objects.create(company_id=self.cid, name="Test", code="K1")
        for job in (self.a, self.b):
            MoldRequirement.objects.create(order=job.order, mold=mold, status="ready", deadline=job.deadline)
        self.b.center = "Pres 8"
        self.b.save()
        self.book(self.a)
        self.assertContains(self.book(self.b), "için ayrılmış")
        self.client.post(reverse("cancel_work_order", args=[self.cid, self.a.pk]), {"reason": "Test"})
        self.assertContains(self.book(self.b), "Kapasite planı güncellendi")

    def test_overnight_and_deadline(self):
        self.assertContains(self.book(self.a, "02T11:00", "02T08:00"), "başlangıçtan sonra")
        self.assertContains(self.book(self.a, "07T11:00", "08T08:00"), "aşamaz")
        self.book(self.a, "01T23:00", "02T06:00")
        self.book(self.b, "02T08:00", "03T00:00")
        for day, count in [(1, 1), (2, 2), (3, 0)]:
            response = self.client.get(reverse("capacity", args=[self.cid]),
                                       {"day": f"2026-12-{day:02}", "center": "pres"})
            self.assertEqual(response.context["page"].paginator.count, count)

    def test_permissions(self):
        Membership.objects.update(manager=False)
        self.assertEqual(self.book(self.a).status_code, 403)
        self.assertFalse(CapacitySlot.objects.exists())
