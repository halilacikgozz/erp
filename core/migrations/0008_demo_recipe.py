from django.db import migrations


def demo_recipe(apps, schema_editor):
    db = schema_editor.connection.alias
    orders = apps.get_model("core", "Order").objects.using(db)
    lines = apps.get_model("core", "RecipeLine").objects.using(db)
    materials = apps.get_model("core", "Material").objects.using(db)
    demo = orders.filter(
        company__name="Özdekan", number="5444", customer="Demo müşteri", quantity=8,
        stage="draft", started=False, product__name="Elastomer mesnet",
        product__units_per_item=8, product__stock__item="Sac",
    ).first()
    if not demo or lines.filter(product_id=demo.product_id).exists():
        return
    sheet, created = materials.get_or_create(
        company_id=demo.company_id, code="DEMO-SAC",
        defaults={"name": "Sac", "kind": "semi", "unit": "adet"},
    )
    if created:
        lines.create(product_id=demo.product_id, material=sheet, quantity=8)


class Migration(migrations.Migration):
    dependencies = [("core", "0007_membership_inspector")]
    operations = [migrations.RunPython(demo_recipe, migrations.RunPython.noop)]
