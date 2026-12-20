from uuid import uuid4

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .models import PersonalView, ScreenRevision
from .order_schema import CALCULATED, CORE, KINDS, LABELS, SCREEN, OrderSchema, defaults


class AddColumn(forms.Form):
    label = forms.CharField(label="Alan adı", max_length=64)
    kind = forms.ChoiceField(label="Veri türü", choices=KINDS.items())
    options = forms.CharField(label="Seçenekler", max_length=2500, required=False,
                              widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Her satıra bir seçenek"}))

    def clean_options(self):
        if self.cleaned_data.get("kind") != "choice":
            return []
        items = [s.strip() for s in self.cleaned_data["options"].splitlines() if s.strip()]
        if not 2 <= len(items) <= 50 or len(set(items)) != len(items) or max(map(len, items)) > 80:
            raise ValidationError("2–50 farklı seçenek girin. Her biri en fazla 80 karakter olabilir.")
        return items


def unique_labels(columns):
    labels = [c["label"].casefold() for c in columns]
    if len(set(labels)) != len(labels):
        raise ValidationError("Her alanın başlığı farklı olmalı.")


def arrange(post, current, active):
    keys = post.getlist("key")
    if len(keys) != len(active) or set(keys) != set(active):
        raise ValidationError("Alan listesi değişti. Sayfayı yenileyin.")
    # Keep disabled modules' positions and settings intact.
    ordered = iter(keys)
    columns = []
    for old in current:
        if old["key"] not in active:
            columns.append(old)
            continue
        key = next(ordered)
        col = active[key].copy()
        label = post.get("label_" + key, "").strip()
        if not 1 <= len(label) <= 64:
            raise ValidationError("Alan başlıkları 1–64 karakter olmalı.")
        col["label"] = label
        col["listed"] = "list_" + key in post
        col["entry"] = key in CORE or (key not in CALCULATED and "entry_" + key in post)
        col["required"] = key in CORE or (col["entry"] and "required_" + key in post)
        columns.append(col)
    if not any(c["listed"] and c["key"] in CORE for c in columns):
        raise ValidationError("Listede en az bir temel alan seçin.")
    return columns


def restore(target, current):
    keys = {c["key"] for c in target}
    # Reverting an older revision archives newer fields instead of dropping their identifiers.
    labels = {c["label"].casefold() for c in target}
    result = list(target)
    for c in current:
        if c["key"] in keys:
            continue
        label = c["label"]
        i = 1
        while label.casefold() in labels:
            label = f"{c['label'][:50]} (arşiv {i})"
            i += 1
        labels.add(label.casefold())
        result.append(dict(c, label=label, listed=False, entry=False, required=False))
    return result


@require_http_methods(["GET", "POST"])
def configure(request, cid):
    if not request.manager:
        raise PermissionDenied
    schema = OrderSchema(request.company, request.modules)
    history = ScreenRevision.objects.filter(company=request.company, screen=SCREEN).order_by("-pk")
    post = request.POST
    action = post.get("action")
    editing = schema.active
    add = AddColumn(post if action == "add" else None)
    error = ""
    if request.method == "POST":
        try:
            if post.get("version") != str(schema.version) or post.get("modules") != str(request.company.module_version):
                raise ValidationError("Ayarlar değişti. Kaydetmeden önce sayfayı yenileyin.")
            if action == "save":
                columns = arrange(post, schema.columns, schema.active)
                editing = {c["key"]: c for c in columns if c["key"] in schema.active}
            elif action == "add":
                if not add.is_valid():
                    raise ValidationError("Yeni alan bilgilerini kontrol edin.")
                if len(schema.columns) >= len(LABELS) + 60:
                    raise ValidationError("Bu ekran için 60 özel alan sınırına ulaşıldı.")
                columns = schema.columns + [dict(add.cleaned_data, key="x_" + uuid4().hex,
                                                 listed=True, entry=True, required=False)]
            elif action == "defaults":
                columns = restore(defaults(), schema.columns)
            elif action == "restore" and post.get("revision", "").isascii() and post["revision"].isdigit():
                if len(post["revision"]) > 10:
                    raise ValidationError("Geçersiz sürüm.")
                columns = restore(get_object_or_404(history, pk=post["revision"]).columns, schema.columns)
            else:
                raise ValidationError("Geçersiz işlem.")
            unique_labels(columns)
            if columns != schema.columns:
                ScreenRevision.objects.create(company=request.company, actor=request.user,
                                              screen=SCREEN, columns=columns)
            messages.success(request, "Sipariş alanları kaydedildi.")
            return redirect("order_columns", cid=cid)
        except ValidationError as exc:
            error = exc.messages[0]
    rows = [dict(c, core=k in CORE, calculated=k in CALCULATED, original=LABELS.get(k),
                 type_label=KINDS.get(c["kind"])) for k, c in editing.items()]
    return render(request, "order_columns.html", {
        "title": "Sipariş alanları", "schema": schema, "rows": rows, "add": add, "error": error,
        "history": history.select_related("actor")[:10],
    })


def visible_columns(request, schema):
    options = {k: c for k, c in schema.active.items() if c["entry"] or c["listed"] or k in CALCULATED}
    return selection(request, SCREEN, options)


def selection(request, screen, options):
    personal = PersonalView.objects.filter(user=request.user, company=request.company, screen=screen).first()
    chosen = [options[k] for k in personal.columns if k in options] if personal else []
    if not chosen:
        chosen = [c for c in options.values() if c["listed"]]
    return options, chosen, bool(personal)


@require_http_methods(["GET", "POST"])
def personalize(request, cid):
    schema = OrderSchema(request.company, request.modules)
    options, chosen, _ = visible_columns(request, schema)
    return edit_selection(request, SCREEN, options, chosen, "workspace", "Siparişler")


def edit_selection(request, screen, options, chosen, back, label):
    target = dict(company=request.company, user=request.user, screen=screen)
    error = ""
    if request.method == "POST":
        selected = request.POST.getlist("column")
        if request.POST.get("action") == "reset":
            PersonalView.objects.filter(**target).delete()
        elif not selected or len(set(selected)) != len(selected) or not set(selected).issubset(options):
            error = "En az bir geçerli sütun seçin."
        else:
            PersonalView.objects.update_or_create(**target, defaults={"columns": selected})
        if not error:
            return redirect(back, cid=request.company.pk)
    return render(request, "order_personal.html", {
        "back": back, "label": label, "title": label + " · Sütunlarım", "error": error, "chosen": chosen,
        "rows": chosen + [c for c in options.values() if c not in chosen],
    })
