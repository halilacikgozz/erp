from django.db import migrations


def split_catalog_module(apps, schema_editor):
    Company = apps.get_model("core", "Company")
    database = schema_editor.connection.alias
    for company in Company.objects.using(database).exclude(enabled_modules=None).iterator():
        modules = company.enabled_modules
        if not isinstance(modules, list) or "catalog" not in modules:
            continue
        updated = []
        for key in modules:
            if key == "catalog":
                if "products" not in modules and "products" not in updated:
                    updated.append("products")
                if "recipes" not in modules and "recipes" not in updated:
                    updated.append("recipes")
            elif key not in updated:
                updated.append(key)
        company.enabled_modules = updated
        company.save(update_fields=["enabled_modules"], using=database)


def combine_modules(apps, schema_editor):
    Company = apps.get_model("core", "Company")
    database = schema_editor.connection.alias
    for company in Company.objects.using(database).exclude(enabled_modules=None).iterator():
        modules = company.enabled_modules
        if not isinstance(modules, list) or not ({"products", "recipes"} & set(modules)):
            continue
        updated = [key for key in modules if key not in ("products", "recipes")]
        updated.append("catalog")
        company.enabled_modules = updated
        company.save(update_fields=["enabled_modules"], using=database)


class Migration(migrations.Migration):
    dependencies = [("core", "0018_product_identity_fields")]

    operations = [migrations.RunPython(split_catalog_module, combine_modules)]
