from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from datetime import timedelta


class FormSubmission(models.Model):
    token = models.UUIDField(unique=True)
    created = models.DateTimeField(auto_now_add=True)


class Company(models.Model):
    name = models.CharField(max_length=100, unique=True)
    manufacturing = models.BooleanField(default=False)
    enabled_modules = models.JSONField(null=True, blank=True)
    module_version = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name


class Membership(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, verbose_name="Firma")
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, verbose_name="Kullanıcı")
    manager = models.BooleanField("Modülleri yönetebilir", default=False)
    operator = models.BooleanField("Vardiya bildirebilir", default=False)
    final_inspector = models.BooleanField("Ürün kalitesini onaylayabilir", default=False)
    dispatcher = models.BooleanField("Sevkiyat kaydedebilir", default=False)
    inspector = models.BooleanField("Giriş kalite kontrolünü onaylayabilir", default=False)
    purchase_approver = models.BooleanField("Satın alma talebini onaylayabilir", default=False)
    stock_manager = models.BooleanField("Stok ve lot işlemlerini yönetebilir", default=False)
    receiver = models.BooleanField("Mal kabul teslimi kaydedebilir", default=False)
    lab_technician = models.BooleanField("Laboratuvar numunesi ve testi kaydedebilir", default=False)
    lab_approver = models.BooleanField("Laboratuvar numunesini onaylayabilir", default=False)
    enabled_modules = models.JSONField("Kullanıcı modülleri", null=True, blank=True, default=None)
    module_version = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Firma üyeliği"
        verbose_name_plural = "Firma üyelikleri"
        constraints = [models.UniqueConstraint(fields=["company", "user"], name="unique_company_member")]

    def __str__(self):
        return f"{self.user} · {self.company}"


class ModuleChange(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    actor = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True)
    created = models.DateTimeField(auto_now_add=True)
    before = models.JSONField()
    after = models.JSONField()


class AuditEvent(models.Model):
    """Append-only record of authenticated write requests and their targets."""
    company = models.ForeignKey(Company, null=True, on_delete=models.SET_NULL)
    company_name = models.CharField(max_length=100, blank=True)
    actor = models.ForeignKey("auth.User", null=True, on_delete=models.SET_NULL)
    actor_username = models.CharField(max_length=150, blank=True)
    action = models.CharField(max_length=120)
    route = models.CharField(max_length=120, blank=True)
    object_type = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=80, blank=True)
    object_label = models.CharField(max_length=200, blank=True)
    details = models.JSONField(default=dict, blank=True)
    path = models.CharField(max_length=500)
    method = models.CharField(max_length=10)
    response_status = models.PositiveSmallIntegerField(null=True)
    outcome = models.CharField(max_length=12, default="request", choices=[
        ("completed", "Tamamlandı"), ("rejected", "Reddedildi"), ("request", "Sonuçsuz istek")])
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["company", "-created_at"]),
                   models.Index(fields=["company", "actor", "-created_at"])]



class Lot(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    code = models.CharField(max_length=60)
    item = models.CharField(max_length=100)
    available = models.PositiveIntegerField()


class Recipe(models.Model):
    TYPES = [("bom", "Malzeme reçetesi / ürün ağacı"), ("formula", "Karışım formülü")]
    STATES = [("draft", "Taslak"), ("active", "Yürürlükte"), ("retired", "Kullanımdan kaldırıldı")]
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    code = models.CharField("Reçete kodu", max_length=60)
    name = models.CharField("Reçete adı", max_length=150)
    kind = models.CharField("Tür", max_length=12, choices=TYPES, default="bom")
    version = models.PositiveSmallIntegerField("Revizyon", default=1)
    state = models.CharField("Durum", max_length=10, choices=STATES, default="draft")
    output_quantity = models.DecimalField("Çıktı baz miktarı", max_digits=12, decimal_places=3, default=1)
    output_unit = models.CharField("Çıktı birimi", max_length=20, default="adet")
    description = models.TextField("Açıklama", blank=True, max_length=5000)
    effective_from = models.DateField("Geçerlilik başlangıcı", null=True, blank=True)
    effective_until = models.DateField("Geçerlilik bitişi", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["company", "code", "version"], name="recipe_company_code_version"),
            models.CheckConstraint(condition=models.Q(version__gt=0), name="recipe_version_positive"),
            models.CheckConstraint(condition=models.Q(output_quantity__gt=0), name="recipe_output_positive"),
            models.CheckConstraint(condition=models.Q(effective_until__isnull=True) |
                                   models.Q(effective_from__isnull=True) |
                                   models.Q(effective_until__gte=models.F("effective_from")),
                                   name="recipe_effective_range"),
        ]
        ordering = ["code", "version"]

    def __str__(self):
        return f"{self.code} · {self.name} · R{self.version}"


class Product(models.Model):
    requires_mold = models.BooleanField("Kalıp ataması zorunlu", default=False)
    requires_slot = models.BooleanField("Üretimden önce kapasite planı zorunlu", default=False)
    requires_operations = models.BooleanField("İş emrinden önce hazırlıklar tamamlanmalı", default=False)
    UNITS = [("adet", "adet"), ("kg", "kg"), ("m", "m"), ("m2", "m²"), ("set", "set")]
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    code = models.CharField("Ürün kodu / SKU", max_length=60, blank=True)
    name = models.CharField(max_length=100)
    family = models.CharField("Ürün grubu", max_length=100, blank=True)
    unit = models.CharField("Satış birimi", max_length=10, choices=UNITS, default="adet")
    description = models.TextField("Ürün açıklaması", max_length=3000, blank=True)
    is_active = models.BooleanField("Satışta", default=True)
    stock = models.ForeignKey(Lot, null=True, blank=True, on_delete=models.PROTECT)
    units_per_item = models.PositiveIntegerField(default=1)
    work_center = models.CharField(max_length=60, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "code"], condition=~models.Q(code=""),
                                               name="product_company_sku_unique")]


    def __str__(self):
        return self.name


class Order(models.Model):
    custom_values = models.JSONField(default=dict, blank=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    selected_recipe = models.ForeignKey(Recipe, null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="selected_orders")
    number = models.CharField(max_length=40)
    customer = models.CharField(max_length=100)
    due = models.DateField()
    quantity = models.PositiveIntegerField()
    product_size = models.CharField("Boyut / ebat", max_length=200, blank=True)
    product_type = models.CharField("Ürün tipi", max_length=100, blank=True)
    mold_numbers = models.CharField("Kalıp numarası / numaraları", max_length=200, blank=True)
    volume_per_piece = models.DecimalField("Hacim (dm³/adet)", max_digits=14, decimal_places=3,
                                           null=True, blank=True, validators=[MinValueValidator(Decimal("0.001"))])
    serial_start = models.PositiveIntegerField("Seri sıra başlangıcı", default=1, validators=[MinValueValidator(1)])
    lot_number = models.CharField("Lot numarası", max_length=100, blank=True)
    responsible_person = models.CharField("Sorumlu personel", max_length=150, blank=True)
    details = models.TextField("Ek müşteri talepleri / notlar", blank=True, max_length=20000)
    stage = models.CharField(max_length=12, choices=[("draft", "Satış hazırlığı"), ("planning", "Üretim planlamada")], default="draft")
    sent_at = models.DateTimeField(null=True, blank=True)
    reserved = models.PositiveIntegerField(default=0)
    produced = models.PositiveIntegerField(default=0)
    approved = models.PositiveIntegerField(default=0)
    shipped = models.PositiveIntegerField(default=0)
    started = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "number"], name="company_order_number")]

    @property
    def total_volume(self):
        return self.volume_per_piece * self.quantity if self.volume_per_piece is not None else None

    @property
    def pending(self):
        if self.stage == "planning":
            job = self.work_orders.filter(cancelled_at=None).first()
            if job:
                return job.pending
        return self.produced - self.approved

    @property
    def remaining(self):
        return self.quantity - self.shipped

    @property
    def to_make(self):
        if self.stage == "planning":
            job = self.work_orders.filter(cancelled_at=None).first()
            if job:
                return job.to_make
        return self.quantity - self.produced

    @property
    def ready(self):
        return self.approved - self.shipped if self.company.manufacturing else self.reserved

    @property
    def needed(self):
        return self.quantity * self.product.units_per_item


class Entry(models.Model):
    order = models.ForeignKey(Order, related_name="entries", on_delete=models.PROTECT)
    token = models.UUIDField(unique=True)
    label = models.CharField(max_length=200)
    amount = models.PositiveIntegerField()
    created = models.DateTimeField(auto_now_add=True)


class Material(models.Model):
    lab_required = models.BooleanField("Laboratuvar onaylı kaynak zorunlu", default=False)
    whole_units = models.BooleanField("İhtiyacı tam birime yukarı yuvarla", default=False)
    KINDS = [("raw", "Hammadde"), ("semi", "Yarı mamul")]
    UNITS = [("adet", "adet"), ("kg", "kg"), ("m", "m"), ("m2", "m²"), ("litre", "litre")]
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    code = models.CharField("Kod", max_length=60)
    name = models.CharField("Ad", max_length=150)
    kind = models.CharField("Tür", max_length=10, choices=KINDS)
    unit = models.CharField("Birim", max_length=10, choices=UNITS)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "code"], name="material_company_code")]

    def __str__(self):
        return f"{self.code} · {self.name} ({self.get_unit_display()})"


class MaterialLot(models.Model):
    @property
    def has_quality_source(self):
        if hasattr(self, "mix_sample"):
            return self.mix_sample.status == "approved"
        if not hasattr(self, "delivery"):
            return False
        delivery = self.delivery
        return bool(delivery.accepted and delivery.purchase.lab_lot_id and
                    delivery.purchase.lab_lot.samples.filter(
                        supplier__iexact=delivery.purchase.supplier, status="approved").exists())

    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="lots")
    code = models.CharField("Lot / depo referansı", max_length=60)
    available = models.DecimalField("Serbest miktar", max_digits=16, decimal_places=3)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(available__gte=0), name="material_stock_nonnegative")]

    def __str__(self):
        return f"{self.material} · {self.code} · #{self.pk} · {self.available}"


class RecipeLine(models.Model):
    product = models.ForeignKey(Product, related_name="recipe_lines", on_delete=models.CASCADE)
    material = models.ForeignKey(Material, on_delete=models.PROTECT)
    quantity = models.DecimalField("Bir ürün için miktar", max_digits=12, decimal_places=3)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="recipe_positive")]


class RecipeComponent(models.Model):
    recipe = models.ForeignKey(Recipe, related_name="components", on_delete=models.PROTECT)
    material = models.ForeignKey(Material, on_delete=models.PROTECT)
    quantity = models.DecimalField("Baz çıktı için miktar", max_digits=12, decimal_places=3)
    scrap_percent = models.DecimalField("Fire yüzdesi", max_digits=6, decimal_places=3, default=0)
    notes = models.CharField("Not", max_length=250, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["recipe", "material"], name="recipe_component_material"),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="recipe_component_positive"),
            models.CheckConstraint(condition=models.Q(scrap_percent__gte=0, scrap_percent__lte=100),
                                   name="recipe_component_scrap_range"),
        ]


class ProductRecipe(models.Model):
    product = models.ForeignKey(Product, related_name="recipe_links", on_delete=models.PROTECT)
    recipe = models.ForeignKey(Recipe, related_name="product_links", on_delete=models.PROTECT)
    is_default = models.BooleanField("Varsayılan reçete", default=False)
    effective_from = models.DateField(null=True, blank=True)
    effective_until = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["product", "recipe"], name="product_recipe_link_unique"),
            models.UniqueConstraint(fields=["product"], condition=models.Q(is_default=True),
                                    name="product_single_default_recipe"),
            models.CheckConstraint(condition=models.Q(effective_until__isnull=True) |
                                   models.Q(effective_from__isnull=True) |
                                   models.Q(effective_until__gte=models.F("effective_from")),
                                   name="product_recipe_effective_range"),
        ]


class SupplierCard(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    name = models.CharField(max_length=150)

    class Meta:
        unique_together = ("company", "name")

    def __str__(self):
        return self.name


class LabLimit(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    subject = models.CharField(max_length=40)
    name = models.CharField(max_length=60)
    minimum = models.DecimalField(max_digits=16, decimal_places=6)
    maximum = models.DecimalField(max_digits=16, decimal_places=6)

    class Meta:
        unique_together = ("company", "subject", "name")


class LabSample(models.Model):
    supplier_card = models.ForeignKey(SupplierCard, null=True, blank=True, on_delete=models.PROTECT)
    pieces = models.PositiveIntegerField("Numune adedi", null=True, blank=True, validators=[MinValueValidator(1)])
    mix_token = models.UUIDField(null=True, unique=True)
    rubber = models.BooleanField(default=False)
    formula = models.ForeignKey(Recipe, null=True, on_delete=models.PROTECT)
    batch_quantity = models.DecimalField(max_digits=16, decimal_places=3, null=True)
    output_lot = models.OneToOneField(MaterialLot, null=True, on_delete=models.PROTECT, related_name="mix_sample")
    STATES = [("pending", "Test/onay bekliyor"), ("approved", "Onaylandı"),
              ("rejected", "Reddedildi")]
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    material = models.ForeignKey(Material, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="lab_samples")
    product = models.ForeignKey(Product, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="lab_samples")
    supplier = models.CharField("Tedarikçi / kaynak", max_length=150, blank=True)
    source_lot = models.CharField("Kaynak lot numarası", max_length=100, blank=True)
    quantity = models.DecimalField("Numune miktarı", max_digits=14, decimal_places=3,
                                   validators=[MinValueValidator(Decimal("0.001"))])
    unit = models.CharField("Birim", max_length=20)
    collected_at = models.DateField("Numune tarihi")
    description = models.CharField("Numune açıklaması", max_length=500, blank=True)
    status = models.CharField(max_length=12, choices=STATES, default="pending")
    created_by = models.ForeignKey("auth.User", related_name="lab_samples_created", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_by = models.ForeignKey("auth.User", related_name="lab_samples_decided", null=True,
                                   on_delete=models.PROTECT)
    decided_at = models.DateTimeField(null=True)
    decision_reason = models.CharField(max_length=500, blank=True)
    lot = models.ForeignKey("LabSampleLot", null=True, blank=True, on_delete=models.PROTECT,
                            related_name="samples")

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.CheckConstraint(condition=(models.Q(material__isnull=False, product__isnull=True) |
                                              models.Q(material__isnull=True, product__isnull=False)),
                                   name="lab_sample_one_subject"),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="lab_sample_positive_quantity"),
        ]

    @property
    def number(self):
        return f"NUM-{self.pk:06d}"

    def __str__(self):
        subject = self.material or self.product
        return f"{self.number} · {subject}"


class MixInput(models.Model):
    sample = models.ForeignKey(LabSample, related_name="inputs", on_delete=models.PROTECT)
    lot = models.ForeignKey(MaterialLot, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=16, decimal_places=3)


class LabTestResult(models.Model):
    stage = models.PositiveSmallIntegerField(null=True)
    measured_on = models.DateField(null=True)
    OUTCOMES = [("pass", "Uygun"), ("fail", "Uygun değil")]
    sample = models.ForeignKey(LabSample, related_name="results", on_delete=models.PROTECT)
    test_name = models.CharField("Test / karakteristik", max_length=150)
    method = models.CharField("Yöntem / cihaz", max_length=150, blank=True)
    measured_value = models.CharField("Ölçülen sonuç", max_length=150)
    unit = models.CharField("Birim", max_length=30, blank=True)
    acceptance_criteria = models.CharField("Kabul kriteri", max_length=200, blank=True)
    outcome = models.CharField(max_length=8, choices=OUTCOMES)
    note = models.CharField("Not", max_length=500, blank=True)
    tested_by = models.ForeignKey("auth.User", on_delete=models.PROTECT)
    tested_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["test_name", "pk"]

    def __str__(self):
        return f"{self.test_name}: {self.measured_value} {self.unit}".strip()


class LabSampleLot(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    code = models.CharField("Laboratuvar lot numarası", max_length=80)
    material = models.ForeignKey(Material, null=True, blank=True, on_delete=models.PROTECT)
    product = models.ForeignKey(Product, null=True, blank=True, on_delete=models.PROTECT)
    supplier = models.CharField(max_length=150, blank=True)
    source_lot = models.CharField(max_length=100, blank=True)
    unit = models.CharField(max_length=20)
    sample_quantity = models.DecimalField(max_digits=16, decimal_places=3)
    created_by = models.ForeignKey("auth.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(fields=["company", "code"], name="lab_sample_lot_company_code"),
            models.CheckConstraint(condition=(models.Q(material__isnull=False, product__isnull=True) |
                                              models.Q(material__isnull=True, product__isnull=False)),
                                   name="lab_sample_lot_one_subject"),
            models.CheckConstraint(condition=models.Q(sample_quantity__gt=0),
                                   name="lab_sample_lot_positive_quantity"),
        ]

    def __str__(self):
        return self.code


class OrderAttachment(models.Model):
    order = models.ForeignKey(Order, related_name="attachments", on_delete=models.CASCADE)
    file = models.FileField(upload_to="orders/%Y/%m/")
    name = models.CharField(max_length=255)
    created = models.DateTimeField(auto_now_add=True)


class MaterialRequirement(models.Model):
    order = models.ForeignKey(Order, related_name="requirements", on_delete=models.PROTECT)
    material = models.ForeignKey(Material, on_delete=models.PROTECT)
    quantity = models.DecimalField("Gerekli miktar", max_digits=16, decimal_places=3)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="requirement_positive")]

    @property
    def reserved(self):
        return sum((a.quantity for a in self.allocations.all() if not hasattr(a, "release")), 0)

    @property
    def consumed(self):
        return sum((a.consumed for a in self.allocations.all()), 0)

    @property
    def held(self):
        return self.reserved - self.consumed

    @property
    def shortage(self):
        return max(0, self.quantity - self.reserved)


class MaterialAllocation(models.Model):
    replacement = models.BooleanField(default=False)
    consumed = models.DecimalField(max_digits=16, decimal_places=3, default=0)

    @property
    def remaining(self):
        return self.quantity - self.consumed
    requirement = models.ForeignKey(MaterialRequirement, related_name="allocations", on_delete=models.PROTECT)
    lot = models.ForeignKey(MaterialLot, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=16, decimal_places=3)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="allocation_positive"),
                       models.CheckConstraint(condition=models.Q(consumed__gte=0, consumed__lte=models.F("quantity")),
                                              name="consumed_within_allocation")]


class PurchaseRequest(models.Model):
    closing_reason = models.CharField(max_length=250, blank=True)
    requirement = models.OneToOneField(MaterialRequirement, related_name="purchase", null=True, blank=True,
                                       on_delete=models.PROTECT)
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    material = models.ForeignKey(Material, on_delete=models.PROTECT)
    lab_lot = models.ForeignKey("LabSampleLot", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="purchase_requests")
    quantity = models.DecimalField(max_digits=16, decimal_places=3)
    deadline = models.DateField("İhtiyaç tarihi")
    supplier = models.CharField("Tedarikçi", max_length=150, blank=True)
    status = models.CharField(max_length=12, choices=[("requested", "Talep edildi"), ("ordered", "Sipariş verildi"), ("received", "Teslim alındı"), ("closed", "Kalanı kapatıldı")], default="requested")
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(requirement__isnull=False) |
                                              models.Q(lab_lot__isnull=False),
                                              name="purchase_request_has_source")]


class Mold(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    code = models.CharField("Kalıp kodu", max_length=60)
    name = models.CharField("Kalıp adı / açıklaması", max_length=150)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "code"], name="mold_company_code")]

    def __str__(self):
        return f"{self.code} · {self.name}"


class MoldRequirement(models.Model):
    order = models.ForeignKey(Order, related_name="mold_requirements", on_delete=models.PROTECT)
    mold = models.ForeignKey(Mold, null=True, blank=True, on_delete=models.PROTECT)
    description = models.CharField("İstenen kalıp", max_length=150)
    deadline = models.DateField("Hazır olma tarihi")
    status = models.CharField(max_length=12, choices=[("requested", "Kalıphane üretim bekliyor"), ("ready", "Kalıp seçildi / hazır")], default="requested")


class PlannedOperation(models.Model):
    order = models.ForeignKey(Order, related_name="operations", on_delete=models.PROTECT)
    name = models.CharField("Operasyon", max_length=150)
    kind = models.CharField("Tür", max_length=10, choices=[("internal", "İç operasyon"), ("external", "Dış operasyon / hizmet alımı")])
    responsible = models.CharField("Birim / hizmet sağlayıcı", max_length=150)
    deadline = models.DateField("Son bitiş tarihi")
    notes = models.TextField("Notlar", blank=True)
    completed = models.BooleanField(default=False)


class Receipt(models.Model):
    stock_lot = models.OneToOneField(MaterialLot, null=True, on_delete=models.PROTECT, related_name="delivery")
    purchase = models.ForeignKey(PurchaseRequest, related_name="receipts", on_delete=models.PROTECT)
    reference = models.CharField("Teslim belgesi / satır no", max_length=80)
    lot_code = models.CharField("Lot kodu", max_length=60)
    quantity = models.DecimalField("Gelen miktar", max_digits=16, decimal_places=3)
    accepted = models.DecimalField(max_digits=16, decimal_places=3, null=True)
    reason = models.CharField(max_length=250, blank=True)
    allocation = models.OneToOneField(MaterialAllocation, null=True, on_delete=models.PROTECT)
    received_by = models.ForeignKey("auth.User", related_name="+", on_delete=models.PROTECT)
    inspected_by = models.ForeignKey("auth.User", related_name="+", null=True, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    inspected_at = models.DateTimeField(null=True)

    @property
    def rejected(self):
        return None if self.accepted is None else self.quantity - self.accepted

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["purchase", "reference"], name="purchase_delivery_reference"),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="receipt_positive"),
            models.CheckConstraint(condition=models.Q(accepted__gte=0, accepted__lte=models.F("quantity")),
                                   name="receipt_acceptance_range"),
        ]


class ScreenRevision(models.Model):
    """Immutable configuration snapshots, scoped to one company and screen."""
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    screen = models.CharField(max_length=40)
    columns = models.JSONField()
    actor = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["company", "screen", "-id"])]


class PersonalView(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE)
    screen = models.CharField(max_length=40)
    columns = models.JSONField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "user", "screen"],
                                               name="personal_screen_view")]


class ReservationRelease(models.Model):
    allocation = models.OneToOneField(MaterialAllocation, on_delete=models.PROTECT, related_name="release")
    reason = models.CharField(max_length=250)
    actor = models.ForeignKey("auth.User", on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)


class WorkOrder(models.Model):
    order = models.ForeignKey(Order, related_name="work_orders", on_delete=models.PROTECT)
    center = models.CharField("İş merkezi", max_length=100)
    responsible = models.CharField("Sorumlu", max_length=100)
    deadline = models.DateField("Planlanan bitiş")
    target = models.PositiveIntegerField()
    actor = models.ForeignKey("auth.User", related_name="+", on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True)
    cancelled_by = models.ForeignKey("auth.User", related_name="+", null=True, on_delete=models.PROTECT)
    reason = models.CharField(max_length=250, blank=True)

    @property
    def status(self):
        if self.cancelled_at:
            return "İptal edildi"
        if not self.order.remaining:
            return "Tamamlandı"
        if self.to_make and self.corrections.filter(kind="reject").exists():
            return "Yeniden üretim bekliyor"
        if self.to_make:
            return "Üretimde" if self.order.started else "Açık · Üretim bekliyor"
        return "Kalite bekliyor" if self.pending else "Sevk bekliyor"

    @property
    def number(self):
        return f"IE-{self.pk:06d}"

    @property
    def pending(self):
        return max(0, self.order.produced - self.order.approved)

    @property
    def to_make(self):
        return self.target - self.order.produced

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["order"], condition=models.Q(cancelled_at__isnull=True),
                                    name="one_open_work_order"),
            models.CheckConstraint(condition=models.Q(target__gt=0), name="work_order_positive_target"),
        ]


class Shift(models.Model):
    job = models.ForeignKey(WorkOrder, on_delete=models.PROTECT, related_name="shifts")
    token = models.UUIDField(unique=True)
    day = models.DateField("Üretim tarihi")
    period = models.CharField("Vardiya", max_length=40)
    worker = models.CharField("Personel", max_length=100)
    minutes = models.PositiveSmallIntegerField("Çalışma süresi (dk)")
    quantity = models.PositiveIntegerField("Üretilen adet")
    approved = models.PositiveIntegerField(default=0)
    shipped = models.PositiveIntegerField(default=0)
    rejected = models.PositiveIntegerField(default=0)
    rejected_before = models.PositiveIntegerField(default=0)
    actor = models.ForeignKey("auth.User", on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)

    @property
    def pending(self):
        return self.quantity - self.approved - self.rejected_before

    @property
    def plan_warning(self):
        slot = self.job.slots.filter(cancelled_at=None).first()
        if not slot:
            return "Kapasite planı yok"
        from django.utils.timezone import localdate
        if not localdate(slot.starts) <= self.day <= localdate(slot.ends - timedelta(microseconds=1)):
            return "Plan dışı gün"
        minutes = self.job.shifts.aggregate(total=models.Sum("minutes"))["total"]
        if minutes * 60 > (slot.ends - slot.starts).total_seconds():
            return "Plan süresi aşıldı"
        return ""

    @property
    def ready(self):
        return self.approved - self.shipped

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0, minutes__range=(1, 1440),
                shipped__lte=models.F("approved"), approved__lte=models.F("quantity"),
                rejected__lte=models.F("quantity"), rejected_before__lte=models.F("rejected")), name="shift_bounds"),
        ]


class MaterialUse(models.Model):
    shift = models.ForeignKey(Shift, related_name="uses", on_delete=models.PROTECT)
    requirement = models.ForeignKey(MaterialRequirement, on_delete=models.PROTECT)
    lot = models.ForeignKey(MaterialLot, on_delete=models.PROTECT)
    allocation = models.ForeignKey(MaterialAllocation, null=True, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=16, decimal_places=3)
    scrap = models.BooleanField(default=False)
    reason = models.CharField(max_length=250, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="material_use_positive"),
            models.CheckConstraint(condition=models.Q(scrap=True, allocation__isnull=True) |
                models.Q(scrap=False, allocation__isnull=False), name="material_use_source"),
        ]


class ShiftEvent(models.Model):
    @property
    def net_quantity(self):
        return self.quantity - sum(c.quantity for c in self.productioncorrection_set.all())
    shift = models.ForeignKey(Shift, related_name="events", on_delete=models.PROTECT)
    token = models.UUIDField(unique=True)
    kind = models.CharField(max_length=10, choices=[("approve", "Kalite onayı"), ("ship", "Sevkiyat")])
    quantity = models.PositiveIntegerField()
    reference = models.CharField(max_length=100)
    actor = models.ForeignKey("auth.User", on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="shift_event_positive"),
            models.UniqueConstraint(fields=["shift", "kind", "reference"], name="shift_event_document"),
        ]


class CapacitySlot(models.Model):
    job = models.ForeignKey(WorkOrder, related_name="slots", on_delete=models.PROTECT)
    center_key = models.CharField(max_length=300)
    starts = models.DateTimeField("Başlangıç")
    ends = models.DateTimeField("Bitiş")
    actor = models.ForeignKey("auth.User", related_name="+", on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True)
    cancelled_by = models.ForeignKey("auth.User", related_name="+", null=True, on_delete=models.PROTECT)
    reason = models.CharField(max_length=250, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(ends__gt=models.F("starts")), name="slot_positive"),
            models.UniqueConstraint(fields=["job"], condition=models.Q(cancelled_at=None),
                                    name="one_current_slot_per_job"),
        ]
        indexes = [models.Index(fields=["center_key", "starts", "ends"])]


class ProductionCorrection(models.Model):
    shift = models.ForeignKey(Shift, null=True, on_delete=models.PROTECT)
    from_pending = models.BooleanField(default=False)
    job = models.ForeignKey(WorkOrder, on_delete=models.PROTECT, related_name="corrections")
    kind = models.CharField(max_length=12, choices=[("reject", "Ürün reddi"), ("reverse", "Sevk iptali")])
    token = models.UUIDField(unique=True)
    quantity = models.PositiveIntegerField()
    reason = models.CharField(max_length=250)
    actor = models.ForeignKey("auth.User", on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    shift_event = models.ForeignKey(ShiftEvent, null=True, blank=True, on_delete=models.PROTECT)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="correction_positive")]


class OrderRecipeLine(models.Model):
    order = models.ForeignKey(Order, related_name="recipe_lines", on_delete=models.PROTECT)
    material = models.ForeignKey(Material, on_delete=models.PROTECT)
    quantity = models.DecimalField("Miktar / ürün", max_digits=12, decimal_places=3)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["order", "material"], name="order_recipe_material_unique"),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="order_recipe_positive"),
        ]
