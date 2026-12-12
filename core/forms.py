from django import forms
from .models import Material, MaterialLot, Product, RecipeLine, Mold, MoldRequirement, PlannedOperation, Order


class MaterialForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = ["code", "name", "kind", "unit"]


class MaterialLotForm(forms.ModelForm):
    class Meta:
        model = MaterialLot
        fields = ["material", "code", "available"]

    def clean_available(self):
        value = self.cleaned_data["available"]
        if value < 0:
            raise forms.ValidationError("Stok negatif olamaz.")
        return value


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "work_center"]
        labels = {"name": "Ürün adı", "work_center": "İş merkezi"}


class RecipeForm(forms.ModelForm):
    class Meta:
        model = RecipeLine
        fields = ["product", "material", "quantity"]
        labels = {"product": "Ürün", "material": "Malzeme"}

    def clean_quantity(self):
        value = self.cleaned_data["quantity"]
        if value <= 0:
            raise forms.ValidationError("Miktar sıfırdan büyük olmalı.")
        return value


class MoldForm(forms.ModelForm):
    class Meta:
        model = Mold
        fields = ["code", "name"]


class MoldRequirementForm(forms.ModelForm):
    class Meta:
        model = MoldRequirement
        fields = ["mold", "description", "deadline"]
        labels = {"mold": "Mevcut kalıp (yoksa boş bırakın)"}
        widgets = {"deadline": forms.DateInput(attrs={"type": "date"})}


class OperationForm(forms.ModelForm):
    class Meta:
        model = PlannedOperation
        fields = ["name", "kind", "responsible", "deadline", "notes"]
        widgets = {"deadline": forms.DateInput(attrs={"type": "date"})}


ORDER_TECHNICAL_FIELDS = ["product_size", "product_type", "mold_numbers", "volume_per_piece",
                          "serial_start", "lot_number", "responsible_person", "details"]


class OrderTechnicalForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ORDER_TECHNICAL_FIELDS
        widgets = {"details": forms.Textarea(attrs={"rows": 3})}
        help_texts = {
            "product_size": "Örn. 300 × 400 × 80 mm; ölçü birimini de belirtin.",
            "mold_numbers": "Birden fazla kalıp numarasını virgülle ayırabilirsiniz. Kalıp ataması planlamada yapılır.",
            "responsible_person": "Personel adı olarak kaydedilir; personel kartı bağlantısı henüz yok.",
            "volume_per_piece": "Bir adet ürünün hacmi. Sipariş adediyle karıştırılmamalıdır.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Eski istemciler ve mevcut siparişler için eksik değer 1 kabul edilir.
        self.fields["serial_start"].required = False

    def clean_serial_start(self):
        value = self.cleaned_data["serial_start"]
        if value is None:
            return 1
        if value < 1:
            raise forms.ValidationError("Seri sıra başlangıcı en az 1 olmalı.")
        return value


class OrderCreateForm(OrderTechnicalForm):
    class Meta(OrderTechnicalForm.Meta):
        fields = ["number", "customer", "product", "quantity", "due"] + ORDER_TECHNICAL_FIELDS
        labels = {"number": "Sipariş numarası", "customer": "Müşteri / firma", "product": "Ürün adı",
                  "quantity": "Sipariş adedi", "due": "Teslim tarihi"}
        widgets = {**OrderTechnicalForm.Meta.widgets, "due": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, company, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.company = company
        self.fields["product"].queryset = Product.objects.filter(company=company)
        self.fields["quantity"].min_value = 1
        self.fields["quantity"].max_value = 1000000
        self.fields["quantity"].widget.attrs.update(min=1, max=1000000)

    def clean_quantity(self):
        value = self.cleaned_data["quantity"]
        if not 1 <= value <= 1000000:
            raise forms.ValidationError("Sipariş adedi 1 ile 1.000.000 arasında olmalı.")
        return value

    def clean_number(self):
        value = self.cleaned_data["number"]
        if Order.objects.filter(company=self.instance.company, number=value).exists():
            raise forms.ValidationError("Bu sipariş numarası firmada zaten kullanılıyor.")
        return value
