from functools import partial
from . import order_recipes, corrections, capacity, reports, production, work_orders, inventory, procurement, column_views, order_list, operation_lists
from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path
from . import company_views as firms, planning_views as pv, receiving, laboratory, views


def route(suffix, view, name, *modules):
    return path("firma/<int:cid>/" + suffix, firms.company_view(view, *modules), name=name)


urlpatterns = [
    path("", firms.index, name="index"),
    path("giris/", firms.ERPLoginView.as_view(), name="login"),
    path("ilk-kurulum/", firms.initial_setup, name="initial_setup"),
    path("cikis/", auth.LogoutView.as_view(), name="logout"),
    path("yonetim/", admin.site.urls),
    path("firmalar/yeni/", firms.create_company, name="create_company"),
    route("baslangic/", firms.home, "company_home"),
    route("moduller/", firms.modules, "modules"),
    route("kullanicilar/", firms.members, "members"),
    route("kullanicilar/<int:mid>/", firms.member_access, "member_access"),
    route("islem-kayitlari/", firms.audit_log, "audit_log"),
    route("siparis-alanlari/", column_views.configure, "order_columns", "sales"),
    route("sutunlarim/", column_views.personalize, "order_personal", "sales"),
    route("", order_list.orders, "workspace", "sales"),
    route("siparis/<int:oid>/", views.workspace, "order", "sales"),
    route("yeni/", views.create, "create", "sales", "products"),
    route("siparis/<int:oid>/islem/", views.change, "change", "sales", "stock"),
    route("stok/sutunlarim/", operation_lists.preferences("stock"), "stock_personal", "stock"),
    route("stok/uzlastirma/", inventory.audit, "inventory_audit", "stock"),
    route("stok/rezervasyonlar/", inventory.reservations, "reservations", "stock"),
    route("stok/", operation_lists.stock, "stock", "stock"),
    route("is-emirleri/takvim/", capacity.calendar, "capacity", "jobs", "planning"),
    route("is-emirleri/<int:jid>/zaman/", capacity.change, "book_slot", "jobs", "planning"),
    route("is-emirleri/rapor/", reports.register, "shifts", "jobs"),
    route("is-emirleri/rapor/sutunlarim/", operation_lists.preferences("shifts"), "shift_personal", "jobs"),
    route("is-emirleri/sutunlarim/", operation_lists.preferences("jobs"), "jobs_personal", "jobs"),
    route("is-emirleri/<int:jid>/vardiya/<int:sid>/ret/", corrections.reject, "reject_output", "jobs"),
    route("is-emirleri/<int:jid>/vardiya/<int:sid>/sevk-iptal/", corrections.reverse_shipment, "reverse_shipment", "jobs", "stock", "sales"),
    route("is-emirleri/<int:jid>/vardiya/", production.record, "shift_record", "jobs", "stock"),
    route("is-emirleri/<int:jid>/vardiya/<int:sid>/onay/", partial(production.decide, kind="approve"),
          "shift_approve", "jobs"),
    route("is-emirleri/<int:jid>/vardiya/<int:sid>/sevk/", partial(production.decide, kind="ship"),
          "shift_ship", "jobs", "stock", "sales"),
    route("is-emirleri/<int:jid>/", work_orders.detail, "work_order", "jobs"),
    route("is-emirleri/<int:jid>/iptal/", work_orders.cancel, "cancel_work_order", "jobs", "planning"),
    route("is-emirleri/", operation_lists.jobs, "jobs", "jobs"),
    route("urunler/", pv.catalog, "catalog", "products"),
    route("receteler/", pv.recipes, "recipes", "recipes"),
    route("laboratuvar/", laboratory.samples, "laboratory", "laboratory"),
    route("planlama/", pv.planning, "planning", "planning"),
    route("planlama/<int:oid>/", pv.planning, "plan_order", "planning"),
    route("planlama/<int:oid>/islem/", pv.plan_action, "plan_action", "planning"),
    route("siparis/<int:oid>/gonder/", pv.submit, "submit_planning", "sales", "planning", "recipes"),
    route("siparis/<int:oid>/recete/", order_recipes.update, "order_recipe", "sales", "recipes"),
    route("siparis/<int:oid>/detay/", pv.order_details, "order_details", "sales"),
    route("dosya/<int:aid>/", pv.download, "download", "sales"),
    route("satin-alma/sutunlarim/", operation_lists.preferences("purchasing"), "purchase_personal", "purchasing"),
    route("satin-alma/", procurement.register, "purchasing", "purchasing"),
    route("satin-alma/<int:pid>/", procurement.place, "purchase_action", "purchasing"),
    route("mal-kabul/", receiving.queue, "receiving", "receiving"),
    route("mal-kabul/<int:pid>/teslim/", receiving.deliver, "deliver", "receiving", "stock", "purchasing"),
    route("mal-kabul/<int:rid>/kontrol/", receiving.inspect, "inspect", "receiving", "stock", "purchasing"),
    route("kaliphane/", pv.moldshop, "moldshop", "molds"),
    route("kaliphane/<int:mid>/", pv.mold_action, "mold_action", "molds"),
]
