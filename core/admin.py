from django.contrib import admin
from .models import AuditEvent, Membership


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("company", "user", "manager", "inspector", "operator", "final_inspector", "dispatcher", "purchase_approver", "stock_manager", "receiver", "lab_technician", "lab_approver")
    list_filter = ("company", "manager", "inspector", "operator", "final_inspector", "dispatcher", "purchase_approver", "stock_manager", "receiver", "lab_technician", "lab_approver")
    search_fields = ("user__username", "company__name")

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    has_add_permission = has_change_permission = has_delete_permission = has_view_permission


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "company_name", "actor_username", "action", "object_type", "object_id", "response_status")
    list_filter = ("company_name", "action", "response_status")
    search_fields = ("actor_username", "action", "object_label", "path")
    readonly_fields = tuple(field.name for field in AuditEvent._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
