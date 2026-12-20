from decimal import Decimal
from importlib import import_module
from types import SimpleNamespace

from django.apps import apps
from django.db import connection
from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from .models import (AuditEvent, Company, Material, Membership, Order, Product, ProductRecipe, Recipe,
                     RecipeComponent, RecipeLine, OrderRecipeLine)
from .planning import send_to_planning


class IndependentRecipeTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="RecipeCo", manufacturing=True,
                                              enabled_modules=["sales", "products", "recipes", "planning"])
        self.product = Product.objects.create(company=self.company, code="P-1", name="Product")
        self.material = Material.objects.create(company=self.company, code="M-1", name="Material",
                                                kind="raw", unit="adet")

    def test_recipe_exists_independently_and_links_to_product(self):
        recipe = Recipe.objects.create(company=self.company, code="R-1", name="Assembly",
                                       state="active", output_quantity=2, output_unit="adet")
        ProductRecipe.objects.create(product=self.product, recipe=recipe, is_default=True)
        component = RecipeComponent.objects.create(recipe=recipe, material=self.material,
                                                   quantity=3, scrap_percent=5)

        self.assertEqual(recipe.product_links.get().product, self.product)
        self.assertEqual(component.material.company_id, recipe.company_id)
        self.assertFalse(self.product.recipe_lines.exists())

    def test_product_recipe_link_rejects_different_output_unit(self):
        from .forms import ProductRecipeForm
        recipe = Recipe.objects.create(company=self.company, code="R-KG", name="Weight recipe",
                                       state="active", output_quantity=1, output_unit="kg")
        form = ProductRecipeForm({"product": self.product.pk, "recipe": recipe.pk,
            "is_default": "on", "effective_from": "", "effective_until": ""}, company=self.company)
        self.assertFalse(form.is_valid())
        self.assertIn("recipe", form.errors)

    def test_selected_recipe_generates_order_requirement_from_recipe_basis(self):
        recipe = Recipe.objects.create(company=self.company, code="R-2", name="Formula",
                                       kind="formula", state="active", output_quantity=4,
                                       output_unit="adet")
        ProductRecipe.objects.create(product=self.product, recipe=recipe, is_default=True)
        RecipeComponent.objects.create(recipe=recipe, material=self.material, quantity=2,
                                       scrap_percent=10)
        order = Order.objects.create(company=self.company, product=self.product,
                                     selected_recipe=recipe, number="SO-1", customer="Customer",
                                     due="2026-12-31", quantity=8)

        send_to_planning(self.company.pk, order.pk)

        self.assertEqual(order.requirements.get().quantity, Decimal("4.400"))
        self.assertEqual(order.refresh_from_db(), None)
        self.assertEqual(order.selected_recipe_id, recipe.pk)

    def test_recipe_module_builds_standalone_recipe_and_order_can_select_it(self):
        self.company.enabled_modules = ["sales", "products", "recipes", "planning"]
        self.company.save(update_fields=["enabled_modules"])
        user = User.objects.create_user("recipe-manager", password="local-test")
        Membership.objects.create(company=self.company, user=user, manager=True)
        self.client.force_login(user)
        recipes = reverse("recipes", args=[self.company.pk])

        response = self.client.post(recipes, {"action": "recipe_card", "code": "R-WEB",
            "name": "Web recipe", "kind": "bom", "version": "1", "output_quantity": "1",
            "output_unit": "adet", "description": "", "effective_from": "", "effective_until": ""})
        self.assertEqual(response.status_code, 302)
        recipe = Recipe.objects.get(code="R-WEB")
        event = AuditEvent.objects.get(route="recipes", actor=user, object_id=str(recipe.pk))
        self.assertEqual((event.action, event.object_label, event.outcome),
                         ("Reçete oluşturma", "R-WEB · Web recipe", "completed"))
        self.client.post(recipes, {"action": "component", "recipe": recipe.pk,
            "material": self.material.pk, "quantity": "2", "scrap_percent": "0", "notes": ""})
        self.client.post(recipes, {"action": "recipe_state", "recipe": recipe.pk, "state": "active"})
        self.client.post(recipes, {"action": "product_recipe", "product": self.product.pk,
            "recipe": recipe.pk, "is_default": "on", "effective_from": "", "effective_until": ""})

        create_url = reverse("create", args=[self.company.pk])
        response = self.client.post(create_url, {"number": "SO-WEB", "customer": "Customer",
            "product": self.product.pk, "selected_recipe": recipe.pk, "quantity": "4",
            "due": "2026-12-31", "layout_version": "0-0"})
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get(number="SO-WEB")
        self.assertEqual(order.selected_recipe_id, recipe.pk)

    def test_legacy_product_and_order_recipes_are_copied_without_losing_amounts(self):
        RecipeLine.objects.create(product=self.product, material=self.material, quantity=8)
        order = Order.objects.create(company=self.company, product=self.product, number="SO-2",
                                     customer="Customer", due="2026-12-31", quantity=8)
        OrderRecipeLine.objects.create(order=order, material=self.material, quantity=Decimal("7.250"))
        migration = import_module("core.migrations.0017_independent_recipes")

        migration.copy_legacy_recipes(apps, SimpleNamespace(connection=connection))

        product_recipe = ProductRecipe.objects.get(product=self.product, is_default=True).recipe
        order.refresh_from_db()
        self.assertEqual(product_recipe.components.get().quantity, Decimal("8.000"))
        self.assertEqual(order.selected_recipe.components.get().quantity, Decimal("7.250"))
        self.assertEqual(order.recipe_lines.get().quantity, Decimal("7.250"))
