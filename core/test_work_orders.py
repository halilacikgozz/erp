from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Membership, Order, MaterialLot, MoldRequirement, WorkOrder, Mold
from .planning import send_to_planning, reserve, release_reservation


class WorkOrderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")
        cls.order = Order.objects.get(number="5444")
        cls.cid = cls.order.company_id
        cls.actor = User.objects.create_user("plan")
        cls.member = Membership.objects.create(company_id=cls.cid, user=cls.actor, manager=True)
        send_to_planning(cls.cid, cls.order.pk)
        cls.req = cls.order.requirements.get()
        cls.lot = MaterialLot.objects.create(material=cls.req.material, code="L1", available=64)
        cls.action = reverse("plan_action", args=[cls.cid, cls.order.pk])

    def setUp(self):
        self.client.force_login(self.actor)

    def issue(self, deadline=None):
        return self.client.post(self.action, dict(action="issue", deadline=deadline or self.order.due,
                                                  responsible="Operatör", center="Pres 7"))

    def ready(self):
        reserve(self.cid, self.order.pk, self.req.pk, self.lot.pk, "64")

    def test_readiness(self):
        self.assertContains(self.issue(), "ihtiyaçla eşleşmiyor")
        self.ready()
        mold = MoldRequirement.objects.create(order=self.order, description="Takım", deadline=self.order.due)
        self.assertContains(self.issue(), "kalıp henüz hazır değil")
        mold.mold = Mold.objects.create(company_id=self.cid, name="Takım", code="K1")
        mold.status = "ready"
        mold.save()
        self.assertContains(self.issue(self.order.due + timedelta(days=1)), "termininden sonra olamaz")
        self.assertEqual(self.issue().status_code, 302)
        job = WorkOrder.objects.get()
        self.assertEqual(job.target, 8)
        self.assertContains(self.client.get(reverse("jobs", args=[self.cid])), job.number)
        self.assertContains(self.client.get(reverse("work_order", args=[self.cid, job.pk])), "Operatör")

    def test_lock_cancel_reissue(self):
        self.ready()
        self.issue()
        job = WorkOrder.objects.get()
        self.assertContains(self.issue(), "plan değiştirilemez")
        self.assertContains(self.client.post(self.action, {"action": "requirement"}), "plan değiştirilemez")
        with self.assertRaises(ValueError):
            release_reservation(self.cid, self.order.pk, self.req.allocations.get().pk, self.actor, "Lot")
        cancel = reverse("cancel_work_order", args=[self.cid, job.pk])
        self.client.post(cancel, {"reason": ""})
        self.assertFalse(WorkOrder.objects.filter(cancelled_at__isnull=False).exists())
        self.client.post(cancel, {"reason": "Merkez değişikliği"})
        self.client.post(cancel, {"reason": "Tekrar"})
        job.refresh_from_db()
        self.assertEqual(job.reason, "Merkez değişikliği")
        self.assertEqual(self.req.reserved, 64)
        self.assertEqual(self.issue().status_code, 302)
        self.assertEqual(WorkOrder.objects.filter(cancelled_at=None).count(), 1)
        self.assertEqual(WorkOrder.objects.count(), 2)

    def test_permissions(self):
        self.ready()
        self.member.manager = False
        self.member.save()
        self.assertEqual(self.issue().status_code, 403)
        self.member.manager = True
        self.member.save()
        self.issue()
        job = WorkOrder.objects.get()
        other = Order.objects.get(number="T-100").company
        other.enabled_modules = ["jobs", "planning"]
        other.save()
        Membership.objects.create(company=other, user=self.actor, manager=True)
        self.assertEqual(self.client.get(reverse("work_order", args=[other.pk, job.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("cancel_work_order", args=[other.pk, job.pk])).status_code, 404)
        self.order.company.enabled_modules = ["planning", "stock"]
        self.order.company.save()
        self.assertEqual(self.client.get(reverse("work_order", args=[self.cid, job.pk])).status_code, 404)

    def test_started_job_cannot_be_cancelled(self):
        self.ready()
        self.issue()
        job = WorkOrder.objects.get()
        Order.objects.filter(pk=self.order.pk).update(started=True)
        response = self.client.post(reverse("cancel_work_order", args=[self.cid, job.pk]),
                                    {"reason": "Plan değişti"}, follow=True)
        self.assertContains(response, "iptal edilemez")
        job.refresh_from_db()
        self.assertIsNone(job.cancelled_at)

    def test_disabled_jobs_or_stock_cannot_issue(self):
        self.ready()
        for modules in [["planning", "jobs"], ["planning", "stock"]]:
            self.order.company.enabled_modules = modules
            self.order.company.save()
            self.assertEqual(self.issue().status_code, 404)
        self.assertFalse(WorkOrder.objects.exists())
