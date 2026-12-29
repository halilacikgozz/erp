from django import forms
from django.db.models import Q
from datetime import date
from decimal import Decimal
from .order_schema import OrderSchema, LABELS, custom_field
from .recipe_rules import valid_on
from .modules import active_modules
from .models import (Material, MaterialLot, Product, RecipeLine, Recipe, RecipeComponent,
                     ProductRecipe, Mold, MoldRequirement, PlannedOperation, Order)


class MaterialForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = ["code", "name", "kind", "unit", "lab_required", "whole_units"]


class MaterialLotForm(forms.ModelForm):
    class Meta:
        model = MaterialLot
        fields = ["material", "code", "available"]

    def clean(self):
        data = super().clean()
        material, amount = data.get("material"), data.get("available")
        if material and material.whole_units and amount is not None and amount != int(amount):
            self.add_error("available", "Bu kart için tam birim girin.")
        if material and material.lab_required:
            self.add_error("material", "Laboratuvar onaylı malzeme için mal kabul veya hamur hazırlama kullanın.")
        return data

    def clean_available(self):
        value = self.cleaned_data["available"]
        if value < 0:
            raise forms.ValidationError("Stok negatif olamaz.")
        return value


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["code", "name", "family", "unit", "description", "is_active", "work_center", "requires_mold", "requires_slot", "requires_operations"]
        labels = {"name": "Ürün adı", "work_center": "Varsayılan iş merkezi"}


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


class RecipeCardForm(forms.ModelForm):
    version = forms.IntegerField(label="Revizyon", min_value=1, max_value=32767)
    output_quantity = forms.DecimalField(label="Çıktı baz miktarı", min_value=Decimal("0.001"),
                                         max_digits=12, decimal_places=3)

    class Meta:
        model = Recipe
        fields = ["code", "name", "kind", "version", "output_quantity", "output_unit",
                  "description", "effective_from", "effective_until"]
        widgets = {"effective_from": forms.DateInput(attrs={"type": "date"}),
                   "effective_until": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, company, **kwargs):
        super().__init__(*args, **kwargs)
        self.company = company

    def clean(self):
        data = super().clean()
        if data.get("effective_from") and data.get("effective_until") and data["effective_until"] < data["effective_from"]:
            raise forms.ValidationError("Reçete geçerlilik bitişi başlangıçtan önce olamaz.")
        return data


class RecipeComponentForm(forms.ModelForm):
    quantity = forms.DecimalField(label="Miktar / baz çıktı", min_value=Decimal("0.001"),
                                  max_digits=12, decimal_places=3)
    scrap_percent = forms.DecimalField(label="Fire yüzdesi", min_value=Decimal("0"),
                                        max_value=Decimal("100"), max_digits=6, decimal_places=3,
                                        initial=Decimal("0"))

    class Meta:
        model = RecipeComponent
        fields = ["recipe", "material", "quantity", "scrap_percent", "notes"]
        labels = {"recipe": "Reçete", "material": "Malzeme", "quantity": "Miktar / baz çıktı"}

    def __init__(self, *args, company, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["recipe"].queryset = Recipe.objects.filter(company=company)
        self.fields["material"].queryset = Material.objects.filter(company=company)

    def clean_recipe(self):
        recipe = self.cleaned_data["recipe"]
        if recipe.state != "draft":
            raise forms.ValidationError("Yürürlükteki reçete değiştirilemez. Yeni bir revizyon oluşturun.")
        return recipe


class ProductRecipeForm(forms.ModelForm):
    class Meta:
        model = ProductRecipe
        fields = ["product", "recipe", "is_default", "effective_from", "effective_until"]
        labels = {"product": "Ürün", "recipe": "Bağımsız reçete", "is_default": "Varsayılan reçete"}
        widgets = {"effective_from": forms.DateInput(attrs={"type": "date"}),
                   "effective_until": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, company, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(company=company, is_active=True)
        self.fields["recipe"].queryset = Recipe.objects.filter(company=company, state="active")

    def clean(self):
        data = super().clean()
        product, recipe = data.get("product"), data.get("recipe")
        if product and recipe and recipe.output_unit != product.unit:
            self.add_error("recipe", "Reçete çıktı birimi ürünün satış birimiyle eşleşmeli.")
        if data.get("effective_from") and data.get("effective_until") and data["effective_until"] < data["effective_from"]:
            raise forms.ValidationError("Ürün–reçete ilişkisinin bitişi başlangıçtan önce olamaz.")
        return data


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
    volume_per_piece = forms.DecimalField(required=False, localize=True, max_digits=14, decimal_places=3,
                                          min_value=Decimal("0.001"), label="Hacim (dm³/adet)")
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

    def __init__(self, *args, company, modules=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.company = company
        self.schema = OrderSchema(company, modules)
        for key in list(self.fields):
            if key == "selected_recipe":
                continue
            if key not in self.schema.active or not self.schema.active[key]["entry"]:
                del self.fields[key]
        for key, col in self.schema.active.items():
            if not col["entry"]:
                continue
            if key not in LABELS:
                self.fields[key] = custom_field(col)
                value = self.instance.custom_values.get(key)
                if value is not None and col["kind"] == "decimal":
                    value = Decimal(value)
                self.initial[key] = value
            if key in self.fields:
                self.fields[key].label = col["label"]
                self.fields[key].required = col["required"]
        self.order_fields(self.schema.active)
        self.layout_version = f"{self.schema.version}-{company.module_version}"

    def clean(self):
        cleaned = super().clean()
        if self.data.get("layout_version", self.layout_version) != self.layout_version:
            raise forms.ValidationError("Sipariş alanları değişti. Sayfayı yenileyip bilgileri kontrol edin.")
        return cleaned

    def save(self, commit=True):
        values = self.instance.custom_values.copy()
        for key in self.fields:
            if key in LABELS or key == "selected_recipe" or key not in self.data:
                continue
            value = self.cleaned_data.get(key)
            if value in ("", None):
                values.pop(key, None)
            else:
                values[key] = str(value) if isinstance(value, (date, Decimal)) else value
        self.instance.custom_values = values
        return super().save(commit=commit)

    def clean_serial_start(self):
        value = self.cleaned_data["serial_start"]
        if value is None:
            return 1
        if value < 1:
            raise forms.ValidationError("Seri sıra başlangıcı en az 1 olmalı.")
        return value


class OrderCreateForm(OrderTechnicalForm):
    selected_recipe = forms.ModelChoiceField(queryset=Recipe.objects.none(), label="Üretim reçetesi",
                                             required=False, help_text="Ürün varsayılanı önerilir; siparişe uygun reçeteyi seçin.")

    class Meta(OrderTechnicalForm.Meta):
        fields = ["number", "customer", "product", "selected_recipe", "quantity", "due"] + ORDER_TECHNICAL_FIELDS
        labels = {"number": "Sipariş numarası", "customer": "Müşteri / firma", "product": "Ürün adı",
                  "quantity": "Sipariş adedi", "due": "Teslim tarihi"}
        widgets = {**OrderTechnicalForm.Meta.widgets, "due": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, company, modules=None, **kwargs):
        super().__init__(*args, company=company, modules=modules, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(company=company, is_active=True)
        self.fields["selected_recipe"].queryset = Recipe.objects.filter(company=company, state="active")
        self.recipe_options = [
            [link.product_id, link.recipe_id, str(link.recipe),
             max(filter(None, [link.effective_from, link.recipe.effective_from]), default=None),
             min(filter(None, [link.effective_until, link.recipe.effective_until]), default=None), link.is_default]
            for link in ProductRecipe.objects.filter(product__company=company, recipe__company=company,
                recipe__state="active").select_related("recipe", "product")
            if link.recipe.output_unit == link.product.unit
        ] if "recipes" in (modules if modules is not None else active_modules(company)) else []
        if "recipes" not in (modules if modules is not None else active_modules(company)):
            self.fields.pop("selected_recipe")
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

    def clean(self):
        cleaned = super().clean()
        product, recipe = cleaned.get("product"), cleaned.get("selected_recipe")
        due = cleaned.get("due")
        if product and recipe:
            link = ProductRecipe.objects.filter(product=product, recipe=recipe).first()
            if not link:
                self.add_error("selected_recipe", "Bu reçete seçilen ürünle ilişkilendirilmemiş.")
            elif recipe.output_unit != product.unit:
                self.add_error("selected_recipe", "Reçete çıktı birimi ürünün satış birimiyle eşleşmeli.")
            elif due and not valid_on(recipe, due):
                self.add_error("selected_recipe", "Reçete teslim tarihinde geçerli değil.")
            elif due and ((link.effective_from and link.effective_from > due) or
                          (link.effective_until and link.effective_until < due)):
                self.add_error("selected_recipe", "Bu ürün–reçete ilişkisi sipariş termininde geçerli değil.")
        if product and not recipe and "selected_recipe" in self.fields:
            defaults = ProductRecipe.objects.filter(product=product, is_default=True, recipe__state="active")
            if due:
                defaults = defaults.filter(Q(effective_from__isnull=True) | Q(effective_from__lte=due),
                                           Q(effective_until__isnull=True) | Q(effective_until__gte=due))
            default = defaults.select_related("recipe").first()
            if default:
                if due and not valid_on(default.recipe, due):
                    self.add_error("selected_recipe", "Varsayılan reçete teslim tarihinde geçerli değil.")
                elif default.recipe.output_unit == product.unit:
                    cleaned["selected_recipe"] = default.recipe
                else:
                    self.add_error("selected_recipe", "Ürün varsayılan reçetesinin çıktı birimi eşleşmiyor.")
        return cleaned
