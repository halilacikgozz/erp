from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(name="Company", fields=[
            ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("name", models.CharField(max_length=100, unique=True)),
            ("manufacturing", models.BooleanField(default=False))
        ]),
        migrations.CreateModel(name="Lot", fields=[
            ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("company", models.ForeignKey("core.company", on_delete=models.PROTECT)),
            ("code", models.CharField(max_length=60)),
            ("item", models.CharField(max_length=100)),
            ("available", models.PositiveIntegerField())
        ]),
        migrations.CreateModel(name="Product", fields=[
            ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("company", models.ForeignKey("core.company", on_delete=models.PROTECT)),
            ("name", models.CharField(max_length=100)),
            ("stock", models.ForeignKey("core.lot", on_delete=models.PROTECT)),
            ("units_per_item", models.PositiveIntegerField(default=1)),
            ("work_center", models.CharField(max_length=60, blank=True))
        ]),
        migrations.CreateModel(name="Order", fields=[
            ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("company", models.ForeignKey("core.company", on_delete=models.PROTECT)),
            ("product", models.ForeignKey("core.product", on_delete=models.PROTECT)),
            ("number", models.CharField(max_length=40)),
            ("customer", models.CharField(max_length=100)),
            ("due", models.DateField()),
            ("quantity", models.PositiveIntegerField()),
            ("reserved", models.PositiveIntegerField(default=0)),
            ("produced", models.PositiveIntegerField(default=0)),
            ("approved", models.PositiveIntegerField(default=0)),
            ("shipped", models.PositiveIntegerField(default=0)),
            ("started", models.BooleanField(default=False))
        ], options={"constraints": [models.UniqueConstraint(fields=["company","number"], name="company_order_number")]}),
        migrations.CreateModel(name="Entry", fields=[
            ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("order", models.ForeignKey("core.order", related_name="entries", on_delete=models.PROTECT)),
            ("token", models.UUIDField(unique=True)),
            ("label", models.CharField(max_length=200)),
            ("amount", models.PositiveIntegerField()),
            ("created", models.DateTimeField(auto_now_add=True))
        ]),
    ]
