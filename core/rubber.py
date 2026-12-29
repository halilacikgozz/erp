from decimal import Decimal

from django import forms
from uuid import uuid4
from django.utils import timezone

from .recipe_rules import amount_for, check_mass, valid_on
from .models import LabLimit, Product, LabSample, LabTestResult, Material, MaterialLot, MixInput, Recipe


STAGES = {
    1: [("Sertlik", "Shore A"), ("Kopma uzaması", "%"), ("Kopma dayanımı", "MPa"), ("Yoğunluk", "")],
    2: [("MH", "dN·m"), ("ML", "dN·m"), ("TS1", "dk:sn"), ("TS2", "dk:sn"), ("T90", "dk:sn")],
}


def limit_key(sample):
    if sample.formula_id:
        return f"recipe:{sample.formula_id}"
    if sample.material_id:
        return f"material:{sample.material_id}"
    return f"product:{sample.product_id}"


class LimitForm(forms.Form):
    subject = forms.ChoiceField(label="Kart veya karışım revizyonu")
    name = forms.ChoiceField(label="Ölçüm", choices=[
        (name, name + (" (saniye)" if unit == "dk:sn" else f" ({unit})" if unit else ""))
        for tests in STAGES.values() for name, unit in tests])
    minimum = forms.DecimalField(label="Alt sınır", min_value=0, max_digits=16, decimal_places=6, localize=True)
    maximum = forms.DecimalField(label="Üst sınır", min_value=0, max_digits=16, decimal_places=6, localize=True)

    def __init__(self, company, data=None):
        super().__init__(data)
        self.fields["subject"].choices = [
            (f"{key}:{obj.pk}", f"{label} · {obj}")
            for key, label, qs in (("material", "Malzeme", Material.objects.filter(company=company)),
                                   ("product", "Ürün", Product.objects.filter(company=company)),
                                   ("recipe", "Formül", Recipe.objects.filter(company=company, kind="formula")))
            for obj in qs]

    def clean(self):
        data = super().clean()
        if not self.errors and data["minimum"] > data["maximum"]:
            self.add_error("maximum", "Üst sınır alt sınırdan küçük olamaz.")
        return data


class StageForm(forms.Form):
    date = forms.DateField(label="Test tarihi", initial=timezone.localdate, widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
    outcome = forms.ChoiceField(label="Aşama sonucu", choices=[("", "Seçin"), *LabTestResult.OUTCOMES])

    def __init__(self, stage, data=None, sample=None):
        super().__init__(data)
        self.stage = stage
        self.limits = {limit.name: limit for limit in LabLimit.objects.filter(
            company=sample.company_id, subject=limit_key(sample))} if sample else {}
        for i, (name, unit) in enumerate(STAGES[stage]):
            label = f"{name} ({unit})" if unit else name
            if unit == "dk:sn":
                field = forms.RegexField(r"^[0-9]+:[0-5][0-9]$", max_length=12, help_text="Örn. 3:05")
            else:
                field = forms.DecimalField(min_value=0, max_digits=16, decimal_places=6, localize=True)
            if name in self.limits:
                rule = self.limits[name]
                field.help_text = f"{field.help_text} Kabul aralığı {rule.minimum:f} – {rule.maximum:f}" + (
                    " saniye" if unit == "dk:sn" else "")
            field.label = label
            self.fields[f"value{i}"] = field
        self.order_fields(["date", *[f"value{i}" for i in range(len(STAGES[stage]))], "outcome"])

    def clean(self):
        data = super().clean()
        if data.get("date") and data["date"] > timezone.localdate():
            self.add_error("date", "Test tarihi gelecekte olamaz.")
        if data.get("outcome") == "pass":
            for i, (name, _) in enumerate(STAGES[self.stage]):
                key = f"value{i}"
                if key not in data:
                    continue
                if name in self.limits:
                    rule = self.limits[name]
                    value = data[key]
                    if isinstance(value, str):
                        minutes, seconds = map(int, value.split(":"))
                        value = minutes * 60 + seconds
                    if not rule.minimum <= value <= rule.maximum:
                        self.add_error(key, "Kabul aralığı dışında. Ölçümü kontrol edin veya uygun değil seçin.")
                        continue
                if name == "Sertlik" and data[key] > 100:
                    self.add_error(key, "Shore A değeri 100'ü aşamaz.")
                elif data[key] == 0 and self.stage == 1:
                    self.add_error(key, "Sıfır ölçümle uygun kararı verilemez.")
        return data

    def record(self, sample, user):
        for i, (name, unit) in enumerate(STAGES[self.stage]):
            rule = self.limits.get(name)
            criteria = (f"{rule.minimum:f} – {rule.maximum:f}" + (" saniye" if unit == "dk:sn" else "")) if rule else ""
            LabTestResult.objects.create(sample=sample, acceptance_criteria=criteria, stage=self.stage, test_name=name, unit=unit,
                measured_on=self.cleaned_data["date"], measured_value=str(self.cleaned_data[f"value{i}"]),
                outcome=self.cleaned_data["outcome"], tested_by=user)


def can_mix(request):
    return request.stock_manager and request.lab_technician and {"stock", "recipes"} <= set(request.modules)


def formulas(company):
    return Recipe.objects.filter(company=company, kind="formula", state="active", output_unit="kg",
        output_quantity__gt=0, components__isnull=False).distinct().prefetch_related("components__material")


class MixForm(forms.Form):
    token = forms.UUIDField(initial=uuid4, widget=forms.HiddenInput)
    material = forms.ModelChoiceField(Material.objects.none(), label="Elde edilen hamurun stok kartı")
    batch = forms.DecimalField(label="Hazırlanan hamur (kg)", min_value=Decimal("0.001"), max_digits=16, decimal_places=3)
    quantity = forms.DecimalField(label="Test numunesi (kg)", min_value=Decimal("0.001"), max_digits=14, decimal_places=3)
    date = forms.DateField(label="Numune tarihi", initial=timezone.localdate, widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))

    def __init__(self, recipe, data=None):
        super().__init__(data, auto_id=f"mix{recipe.pk}_%s")
        self.recipe = recipe
        self.fields["material"].queryset = Material.objects.filter(company=recipe.company, unit="kg")
        self.lines = list(recipe.components.all())
        for line in self.lines:
            lots = MaterialLot.objects.filter(material=line.material, material__company=recipe.company,
                                              available__gt=0)
            self.fields[str(line.pk)] = forms.ModelChoiceField(lots,
                label=f"{line.material.name} · {line.quantity} {line.material.unit} + %{line.scrap_percent} fire · kaynak lot")

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        if data["date"] > timezone.localdate() or not valid_on(self.recipe, data["date"]):
            raise forms.ValidationError("Geçmiş veya bugüne ait, reçetenin geçerli olduğu bir tarih girin.")
        try:
            check_mass(self.recipe, self.lines)
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc
        if any(line.material_id == data["material"].pk for line in self.lines):
            self.add_error("material", "Çıktı için girdilerden farklı bir hamur kartı seçin.")
        if LabSample.objects.filter(mix_token=data["token"]).exists():
            raise forms.ValidationError("Bu hamur zaten kaydedildi. Yeni kayıt için sayfayı yenileyin.")
        if data["quantity"] > data["batch"]:
            raise forms.ValidationError("Numune miktarı hamur miktarını aşamaz.")
        self.inputs = []
        for line in self.lines:
            lot = MaterialLot.objects.select_for_update().get(pk=data[str(line.pk)].pk,
                                                                material=line.material)
            if line.material.lab_required and not lot.has_quality_source:
                self.add_error(str(line.pk), "Laboratuvar onaylı kaynak lotu seçin.")
            amount = amount_for(line, data["batch"], self.recipe.output_quantity)
            if not 0 < amount <= lot.available:
                self.add_error(str(line.pk), f"Gereken miktar {amount} {line.material.unit}. LOT bakiyesini kontrol edin.")
            self.inputs.append((lot, amount))
        if sum(q for _, q in self.inputs) < data["batch"]:
            raise forms.ValidationError("Yuvarlanmış toplam girdi çıktıdan az. Miktarı veya reçeteyi kontrol edin.")
        return data

    def record(self, user):
        data = self.cleaned_data
        sample = LabSample.objects.create(company=self.recipe.company, material=data["material"],
            mix_token=data["token"], formula=self.recipe, batch_quantity=data["batch"], quantity=data["quantity"], unit="kg",
            collected_at=data["date"], rubber=True, created_by=user)
        for lot, amount in self.inputs:
            lot.available -= amount
            lot.save(update_fields=["available"])
            MixInput.objects.create(sample=sample, lot=lot, quantity=amount)
        return sample
