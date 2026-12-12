from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class Company(models.Model):
    name = models.CharField(max_length=100, unique=True)
    manufacturing = models.BooleanField(default=False)


class Lot(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    code = models.CharField(max_length=60)
    item = models.CharField(max_length=100)
    available = models.PositiveIntegerField()


class Product(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    name = models.CharField(max_length=100)
    stock = models.ForeignKey(Lot, null=True, blank=True, on_delete=models.PROTECT)
    units_per_item = models.PositiveIntegerField(default=1)
    work_center = models.CharField(max_length=60, blank=True)


    def __str__(self):
        return self.name


class Order(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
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
        return self.produced - self.approved

    @property
    def remaining(self):
        return self.quantity - self.shipped

    @property
    def to_make(self):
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
    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="lots")
    code = models.CharField("Lot / depo referansı", max_length=60)
    available = models.DecimalField("Serbest miktar", max_digits=16, decimal_places=3)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(available__gte=0), name="material_stock_nonnegative")]

    def __str__(self):
        return f"{self.material} · {self.code} · {self.available}"


class RecipeLine(models.Model):
    product = models.ForeignKey(Product, related_name="recipe_lines", on_delete=models.CASCADE)
    material = models.ForeignKey(Material, on_delete=models.PROTECT)
    quantity = models.DecimalField("Bir ürün için miktar", max_digits=12, decimal_places=3)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="recipe_positive")]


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
        return sum((a.quantity for a in self.allocations.all()), 0)

    @property
    def shortage(self):
        return self.quantity - self.reserved


class MaterialAllocation(models.Model):
    requirement = models.ForeignKey(MaterialRequirement, related_name="allocations", on_delete=models.PROTECT)
    lot = models.ForeignKey(MaterialLot, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=16, decimal_places=3)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="allocation_positive")]


class PurchaseRequest(models.Model):
    requirement = models.OneToOneField(MaterialRequirement, related_name="purchase", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=16, decimal_places=3)
    deadline = models.DateField("İhtiyaç tarihi")
    supplier = models.CharField("Tedarikçi", max_length=150, blank=True)
    status = models.CharField(max_length=12, choices=[("requested", "Talep edildi"), ("ordered", "Sipariş verildi"), ("received", "Teslim alındı")], default="requested")
    created = models.DateTimeField(auto_now_add=True)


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
