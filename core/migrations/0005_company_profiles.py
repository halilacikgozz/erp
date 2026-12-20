from django.db import migrations


def profiles(apps, schema_editor):
    firms = apps.get_model("core", "Company").objects.using(schema_editor.connection.alias)
    basic = ["sales", "catalog", "stock", "purchasing"]
    firms.filter(enabled_modules__isnull=True, manufacturing=False).update(enabled_modules=basic)
    firms.filter(enabled_modules__isnull=True, manufacturing=True).update(
        enabled_modules=basic + ["planning", "molds", "jobs", "technical"]
    )
    firms.filter(name="Özdekan", manufacturing=True).update(
        enabled_modules=basic + ["planning", "molds", "jobs", "technical", "receiving"]
    )


class Migration(migrations.Migration):
    dependencies = [("core", "0004_company_enabled_modules_company_module_version_and_more")]
    operations = [migrations.RunPython(profiles, migrations.RunPython.noop)]
