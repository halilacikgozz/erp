import django.db.models.deletion
from django.db import migrations, models


def backfill_purchase_sources(apps, schema_editor):
    PurchaseRequest = apps.get_model("core", "PurchaseRequest")
    for request in PurchaseRequest.objects.select_related("requirement__order", "requirement__material").iterator():
        request.company_id = request.requirement.order.company_id
        request.material_id = request.requirement.material_id
        request.save(update_fields=["company", "material"])


class Migration(migrations.Migration):
    dependencies = [("core", "0024_membership_lab_approver_membership_lab_technician_and_more")]

    operations = [
        migrations.AddField(
            model_name="purchaserequest", name="company",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, to="core.company"),
        ),
        migrations.AddField(
            model_name="purchaserequest", name="material",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, to="core.material"),
        ),
        migrations.AddField(
            model_name="purchaserequest", name="lab_lot",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                   related_name="purchase_requests", to="core.labsamplelot"),
        ),
        migrations.AlterField(
            model_name="purchaserequest", name="requirement",
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                       related_name="purchase", to="core.materialrequirement"),
        ),
        migrations.RunPython(backfill_purchase_sources, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="purchaserequest", name="company",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="core.company"),
        ),
        migrations.AlterField(
            model_name="purchaserequest", name="material",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="core.material"),
        ),
        migrations.AddConstraint(
            model_name="purchaserequest",
            constraint=models.CheckConstraint(condition=models.Q(requirement__isnull=False) |
                                              models.Q(lab_lot__isnull=False),
                                              name="purchase_request_has_source"),
        ),
    ]
