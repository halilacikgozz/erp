from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Company


class InitialSetupTests(TestCase):
    def test_admin_without_company_can_reach_create_company(self):
        user = User.objects.create_superuser('yonetici', password='GucluParola-2026!')
        self.client.force_login(user)
        home = self.client.get(reverse('index'))
        self.assertContains(home, 'Firma oluştur')
        self.assertContains(home, 'Firma ekle')
        self.assertContains(home, 'app-frame no-sidebar')
        self.assertEqual(self.client.get(reverse('create_company')).status_code, 200)
        self.assertContains(self.client.get(reverse('create_company')), 'app-frame no-sidebar')

    def test_first_run_creates_admin_and_company_then_closes_setup(self):
        self.assertContains(self.client.get(reverse("login")), "İlk kurulum")
        self.assertEqual(self.client.get(reverse("initial_setup")).status_code, 200)
        response = self.client.post(reverse("initial_setup"), {
            "username": "yonetici", "company_name": "Yeni Firma", "profile": "trade",
            "password1": "GucluParola-2026!", "password2": "GucluParola-2026!",
        })
        firm = Company.objects.get(name="Yeni Firma")
        self.assertRedirects(response, reverse("modules", args=[firm.pk]))
        self.assertTrue(User.objects.get(username="yonetici").is_superuser)
        self.assertEqual(self.client.get(reverse("initial_setup")).status_code, 404)
        self.assertNotContains(self.client.get(reverse("login")), "İlk kurulum")
        self.assertEqual(self.client.get(reverse("create_company")).status_code, 200)
