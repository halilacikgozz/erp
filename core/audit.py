"""Small, append-only audit records for authenticated write requests."""
from .models import AuditEvent

ROUTE_LABELS = {
    "create_company": "Firma oluşturma",
    "download": "Sipariş dosyası indirme",
    "members": "Firmaya kullanıcı ekleme",
    "create": "Sipariş oluşturma",
    "change": "Sipariş işlemi",
    "catalog": "Ürün işlemi",
    "recipes": "Reçete işlemi",
    "laboratory": "Laboratuvar işlemi",
    "order_recipe": "Sipariş reçetesi işlemi",
    "submit_planning": "Siparişi planlamaya gönderme",
    "order_details": "Sipariş teknik bilgisi/dosyası",
    "plan_action": "Üretim planı işlemi",
    "purchase_action": "Satın alma siparişi kaydı",
    "deliver": "Satın alma teslim kaydı",
    "inspect": "Mal kabul kalite kararı",
    "shift_record": "Vardiya üretim bildirimi",
    "shift_approve": "Ürün kalite onayı",
    "shift_ship": "Sevkiyat kaydı",
    "reject_output": "Ürün ret kararı",
    "reverse_shipment": "Sevkiyat düzeltmesi",
    "cancel_work_order": "İş emri iptali",
    "book_slot": "Kapasite planı işlemi",
    "mold_action": "Kalıphane işlemi",
    "modules": "Firma modül ayarı",
    "member_access": "Kullanıcı rol/modül yetkisi",
    "member_add": "Firma kullanıcısı ekleme",
}
ACTION_LABELS = {
    "product": "Ürün oluşturma", "recipe_card": "Reçete oluşturma",
    "component": "Reçete bileşeni ekleme", "product_recipe": "Ürün-reçete bağı kurma",
    "recipe_state": "Reçete durumunu değiştirme", "select_recipe": "Sipariş reçetesi seçme",
    "use_product": "Ürün varsayılan reçetesine dönme", "save": "Sipariş özel reçetesi kaydetme",
    "reserve": "Stok rezervasyonu", "release": "Rezervasyon geri alma",
    "purchase": "Satın alma talebi açma", "mold": "Kalıp planlama",
    "operation": "Operasyon planlama", "complete_operation": "Operasyonu tamamlama",
    "material": "Malzeme kartı oluşturma", "lot": "Stok lotu oluşturma",
    "approve": "Ürün kalite onayı", "ship": "Sevkiyat kaydı",
    "book": "Kapasite aralığı ekleme", "remove": "Kapasite aralığı iptali",
    "sample": "Laboratuvar numunesi oluşturma", "result": "Numune test sonucu kaydı",
    "reject": "Ürün ret kararı", "make_lot": "Onaylı numuneleri lotlama",
}


def describe(request):
    match = getattr(request, "resolver_match", None)
    route = match.url_name if match else ""
    raw_action = request.POST.get("action", "")
    action = getattr(request, "audit_action", "") or ACTION_LABELS.get(raw_action) or ROUTE_LABELS.get(route) or route or request.path
    if route == "laboratory" and raw_action in {"approve", "reject"}:
        action = {"approve": "Numune onayı", "reject": "Numune reddi"}[raw_action]
    if route == "plan_action" and raw_action:
        action = ACTION_LABELS.get(raw_action, "Üretim planı işlemi")
    target_type = target_id = target_label = ""
    target = getattr(request, "audit_target", None)
    if target is not None:
        target_type = type(target).__name__
        target_id = str(target.pk)
        bits = [str(getattr(target, key)) for key in ("number", "code", "name")
                if getattr(target, key, None)]
        target_label = " · ".join(dict.fromkeys(bits)) or str(target)
        if target_type == "Membership":
            target_label = target.user.get_username()
        target_label = target_label[:200]
    elif match:
        kw = match.kwargs
        preferred = ("sid", "jid", "oid") if route in {"shift_approve", "shift_ship", "reject_output", "reverse_shipment"} else (
            "aid", "oid", "jid", "pid", "rid", "mid")
        key = next((name for name in preferred if name in kw), None)
        if key:
            target_id = str(kw[key])
            target_type = "Membership" if route == "member_access" else {
                "oid": "Order", "jid": "WorkOrder", "sid": "Shift", "pid": "PurchaseRequest",
                "rid": "Receipt", "mid": "MoldRequirement", "aid": "OrderAttachment"}[key]
    return route, action[:120], target_type[:100], target_id[:80], target_label


def record_request(request, response_status=None):
    """Record request metadata only; never store form values or credentials."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return None
    route, action, object_type, object_id, object_label = describe(request)
    company = getattr(request, "company", None)
    outcome = "completed" if getattr(request, "audit_completed", False) else "request"
    storage = getattr(request, "_messages", None)
    queued = getattr(storage, "_queued_messages", ()) if storage else ()
    if (getattr(request, "audit_rejected", False) or
            (response_status is not None and response_status >= 400) or
            any(message.level >= 40 for message in queued)):
        outcome = "rejected"
    elif any(message.level == 25 for message in queued):
        outcome = "completed"
    event = AuditEvent.objects.create(
        company=company,
        company_name=company.name if company else "",
        actor=user,
        actor_username=user.get_username(),
        action=action,
        route=route,
        object_type=object_type,
        object_id=object_id,
        object_label=object_label,
        details=getattr(request, "audit_details", {}),
        path=request.path[:500],
        method=request.method[:10],
        response_status=response_status,
        outcome=outcome,
    )
    request._audit_recorded = True
    return event


class AuditWriteMiddleware:
    """Catch write endpoints outside the company wrapper, including denied requests."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        write = request.method in {"POST", "PUT", "PATCH", "DELETE"}
        try:
            response = self.get_response(request)
        except Exception as exc:
            if write and not getattr(request, "_audit_recorded", False):
                from django.core.exceptions import PermissionDenied
                from django.http import Http404
                status = 403 if isinstance(exc, PermissionDenied) else 404 if isinstance(exc, Http404) else 500
                record_request(request, status)
            raise
        match = getattr(request, "resolver_match", None)
        download = request.method == "GET" and getattr(match, "url_name", "") == "download"
        if (write or download) and not getattr(request, "_audit_recorded", False):
            record_request(request, response.status_code)
        return response
