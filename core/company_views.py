from contextlib import nullcontext
from functools import wraps
from uuid import UUID, uuid4
from .models import FormSubmission

from django import forms
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_not_required

from .models import Company, Membership, ModuleChange
from .modules import MODULES, PROFILES, active_modules, member_modules
from .audit import record_request


def companies_for(user):
    companies = Company.objects.order_by("pk")
    return companies if user.is_superuser else companies.filter(membership__user=user)


def company_view(view, *required):
    """Check membership and feature gates on the same company as the write."""
    @wraps(view)
    def dispatch(request, cid, **kwargs):
        write = request.method == "POST"
        with transaction.atomic() if write else nullcontext():
            firms = companies_for(request.user)
            company = get_object_or_404(firms.select_for_update() if write else firms, pk=cid)
            request.company = company
            membership = None if request.user.is_superuser else Membership.objects.get(
                user=request.user, company=company)
            request.modules = member_modules(company, membership)
            request.manager = request.user.is_superuser or membership.manager
            request.inspector = request.user.is_superuser or membership.inspector
            request.operator = request.user.is_superuser or membership.operator
            request.final_inspector = request.user.is_superuser or membership.final_inspector
            request.dispatcher = request.user.is_superuser or membership.dispatcher
            request.purchase_approver = request.user.is_superuser or membership.manager or membership.purchase_approver
            request.stock_manager = request.user.is_superuser or membership.manager or membership.stock_manager
            request.receiver = request.user.is_superuser or membership.manager or membership.receiver
            request.lab_technician = request.user.is_superuser or membership.manager or membership.lab_technician
            request.lab_approver = request.user.is_superuser or membership.manager or membership.lab_approver
            if not set(required).issubset(request.modules):
                raise Http404
            # The company lock serializes two submissions of the same rendered form.
            token = request.POST.get("submission") if write else None
            if token:
                try:
                    token = UUID(token)
                except ValueError:
                    raise Http404
            if token and FormSubmission.objects.filter(token=token).exists():
                messages.warning(request, "Bu form daha önce kaydedildi.")
                request.audit_rejected = True
                response = redirect(request.path)
            else:
                response = view(request, cid=cid, **kwargs)
                if token and getattr(request, "audit_completed", False):
                    FormSubmission.objects.create(token=token)
            if write:
                record_request(request, response.status_code)
            return response
    return dispatch


def navigation(request):
    if not request.user.is_authenticated:
        return {}
    return {"submission_id": uuid4, "companies": companies_for(request.user), "company": getattr(request, "company", None),
            "inspector": getattr(request, "inspector", False),
            "modules": getattr(request, "modules", {}), "manager": getattr(request, "manager", False),
            "lab_technician": getattr(request, "lab_technician", False),
            "lab_approver": getattr(request, "lab_approver", False)}


class ERPLoginView(LoginView):
    template_name = "login.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["needs_setup"] = not User.objects.exists()
        return context


def index(request):
    company = companies_for(request.user).first()
    if company:
        return redirect("company_home", cid=company.pk)
    return render(request, "company_home.html", {"title": "Firma seçimi"})


class InitialSetupForm(UserCreationForm):
    company_name = forms.CharField(label="Firma adı", max_length=100)
    profile = forms.ChoiceField(label="Başlangıç şablonu", choices=[
        (key, label) for key, (label, _) in PROFILES.items()
    ])

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "company_name", "profile", "password1", "password2")

    def clean_company_name(self):
        name = self.cleaned_data["company_name"].strip()
        if Company.objects.filter(name=name).exists():
            raise forms.ValidationError("Bu firma adı kullanımda.")
        return name


@login_not_required
@require_http_methods(["GET", "POST"])
def initial_setup(request):
    if User.objects.exists():
        raise Http404
    form = InitialSetupForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            if User.objects.exists():
                raise Http404
            user = form.save(commit=False)
            user.is_staff = True
            user.is_superuser = True
            user.save()
            profile = form.cleaned_data["profile"]
            firm = Company.objects.create(
                name=form.cleaned_data["company_name"],
                manufacturing=profile != "trade",
                enabled_modules=list(PROFILES[profile][1]),
            )
            ModuleChange.objects.create(company=firm, actor=user, before=[], after=firm.enabled_modules)
        login(request, user)
        return redirect("modules", cid=firm.pk)
    return render(request, "initial_setup.html", {"form": form})


def home(request, cid):
    for module in request.modules.values():
        if module.route:
            return redirect(module.route, cid=cid)
    return render(request, "company_home.html", {"title": "Etkin modül yok"})


class CompanyForm(forms.ModelForm):
    profile = forms.ChoiceField(label="Başlangıç şablonu", choices=[
        (key, label) for key, (label, _) in PROFILES.items()
    ])

    class Meta:
        model = Company
        fields = ["name"]
        labels = {"name": "Firma adı"}


@require_http_methods(["GET", "POST"])
def create_company(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    form = CompanyForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        firm = form.save(commit=False)
        profile = form.cleaned_data["profile"]
        firm.manufacturing = profile != "trade"
        firm.enabled_modules = list(PROFILES[profile][1])
        try:
            with transaction.atomic():
                firm.save()
                ModuleChange.objects.create(company=firm, actor=request.user, before=[], after=firm.enabled_modules)
        except IntegrityError:
            form.add_error("name", "Bu firma adı kullanımda.")
        else:
            request.company = firm
            request.audit_target = firm
            request.audit_completed = True
            return redirect("modules", cid=firm.pk)
    return render(request, "company_create.html", {"title": "Yeni firma", "form": form})


class ModuleForm(forms.Form):
    version = forms.IntegerField(widget=forms.HiddenInput)
    selected = forms.MultipleChoiceField(required=False, widget=forms.CheckboxSelectMultiple)

    def __init__(self, company, *args):
        super().__init__(*args, initial={"version": company.module_version,
                                        "selected": list(active_modules(company))})
        self.fields["selected"].choices = [
            (key, spec.label) for key, spec in MODULES.items()
        ]

    def clean_selected(self):
        selected = self.cleaned_data["selected"]
        return [key for key in MODULES if key in selected]


ROLE_FIELDS = ("manager", "inspector", "operator", "final_inspector", "dispatcher", "purchase_approver",
               "stock_manager", "receiver", "lab_technician", "lab_approver")


class MembershipAccessForm(forms.ModelForm):
    version = forms.IntegerField(widget=forms.HiddenInput, required=False)
    enabled_modules = forms.MultipleChoiceField(label="Kullanıcıya açık modüller", required=False,
                                                widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = Membership
        fields = ["version", "enabled_modules", *ROLE_FIELDS]
        labels = {
            "manager": "Firma yöneticisi: modül ve kullanıcı yetkilerini yönetebilir",
            "inspector": "Mal kabul giriş kalite kontrolü yapabilir",
            "operator": "Vardiya üretim bildirimi yapabilir",
            "final_inspector": "Ürün kalite onayı ve ret işlemi yapabilir",
            "dispatcher": "Sevkiyat kaydı ve düzeltmesi yapabilir",
            "purchase_approver": "Satın alma talebini tedarikçiye sipariş olarak onaylayabilir",
            "stock_manager": "Malzeme, lot ve stok rezervasyonu işlemlerini yapabilir",
            "receiver": "Mal kabul teslimini kaydedebilir",
            "lab_technician": "Laboratuvar numunesi ve test sonucu kaydedebilir",
            "lab_approver": "Laboratuvar numunesini onaylayabilir veya reddedebilir",
        }

    def __init__(self, company, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.company = company
        self.fields["enabled_modules"].choices = [(key, spec.label) for key, spec in MODULES.items()]
        self.fields["version"].initial = self.instance.module_version if self.instance.pk else 0
        if self.instance.pk and self.instance.enabled_modules is None:
            self.initial["enabled_modules"] = list(MODULES)

    def clean_enabled_modules(self):
        values = self.cleaned_data["enabled_modules"]
        return [key for key in MODULES if key in values]


class MembershipAddForm(MembershipAccessForm):
    user = forms.ModelChoiceField(queryset=User.objects.none(), label="Mevcut kullanıcı")

    class Meta(MembershipAccessForm.Meta):
        fields = ["user", "version", "enabled_modules", *ROLE_FIELDS]

    def __init__(self, company, *args, **kwargs):
        super().__init__(company, *args, **kwargs)
        current = Membership.objects.filter(company=company).values_list("user_id", flat=True)
        self.fields["user"].queryset = User.objects.filter(is_active=True, is_superuser=False).exclude(
            pk__in=current).order_by("username")


@require_http_methods(["GET", "POST"])
def modules(request, cid):
    if not request.manager:
        raise PermissionDenied
    firm = request.company
    form = ModuleForm(firm, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["version"] != firm.module_version:
            form.add_error(None, "Ayarlar başka bir oturumda değişti. Sayfayı yenileyin.")
        else:
            before = list(active_modules(firm))
            after = form.cleaned_data["selected"]
            if before != after:
                firm.enabled_modules = after
                firm.module_version += 1
                firm.save(update_fields=["enabled_modules", "module_version"])
                ModuleChange.objects.create(company=firm, actor=request.user, before=before, after=after)
                request.audit_target = firm
                request.audit_details = {"modules_before": before, "modules_after": after}
            messages.success(request, "Firma ayarları kaydedildi.")
            return redirect("modules", cid=cid)
    changes = list(firm.modulechange_set.select_related("actor").order_by("-pk")[:8])
    for event in changes:
        event.labels = [("Açıldı" if key in event.after else "Kapandı") + " · " + spec.label
                        for key, spec in MODULES.items() if (key in event.before) != (key in event.after)]
    rows = [(choice, MODULES[choice.data["value"]]) for choice in form["selected"]]
    return render(request, "modules.html", {"title": "Firma modülleri", "form": form,
                                           "rows": rows, "changes": changes})


def members(request, cid):
    if not request.manager:
        raise PermissionDenied
    rows = Membership.objects.filter(company=request.company).select_related("user").order_by("user__username")
    form = MembershipAddForm(request.company, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        membership = form.save(commit=False)
        membership.company = request.company
        membership.module_version = 1
        membership.save()
        request.audit_target = membership
        request.audit_completed = True
        request.audit_details = {"modules": membership.enabled_modules or [],
                                 "roles": [key for key in ROLE_FIELDS if getattr(membership, key)]}
        messages.success(request, f"{membership.user.get_username()} firmaya eklendi ve yetkileri kaydedildi.")
        return redirect("members", cid=cid)
    return render(request, "members.html", {"title": "Kullanıcı ve yetkiler", "rows": rows, "form": form})


def member_access(request, cid, mid):
    if not request.manager:
        raise PermissionDenied
    member = get_object_or_404(Membership.objects.select_related("user"), pk=mid, company=request.company)
    form = MembershipAccessForm(request.company, request.POST if request.method == "POST" else None, instance=member)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["version"] != member.module_version:
            form.add_error(None, "Bu kullanıcı yetkileri başka bir oturumda değişti. Sayfayı yenileyin.")
        elif member.manager and not form.cleaned_data["manager"] and Membership.objects.filter(
                company=request.company, manager=True).count() <= 1:
            form.add_error("manager", "Son firma yöneticisinin yetkisi kaldırılamaz. Önce başka bir yöneticiyi atayın.")
        else:
            changed = form.save(commit=False)
            changed.module_version += 1
            changed.save()
            request.audit_target = changed
            request.audit_completed = True
            request.audit_details = {"modules": changed.enabled_modules or [],
                                     "roles": [key for key in ROLE_FIELDS if getattr(changed, key)]}
            messages.success(request, f"{changed.user.get_username()} yetkileri güncellendi.")
            return redirect("members", cid=cid)
    return render(request, "member_access.html", {"title": "Kullanıcı yetkileri", "member": member, "form": form})


def audit_log(request, cid):
    if not request.manager:
        raise PermissionDenied
    from django.core.paginator import Paginator
    from .models import AuditEvent
    rows = AuditEvent.objects.filter(company=request.company).select_related("actor").order_by("-pk")
    user_id = request.GET.get("user", "")
    if user_id.isdigit():
        rows = rows.filter(actor_id=int(user_id))
    return render(request, "audit_log.html", {"title": "İşlem kayıtları", "page": Paginator(rows, 50).get_page(
        request.GET.get("page")), "members": Membership.objects.filter(company=request.company).select_related("user"),
        "selected_user": user_id})
