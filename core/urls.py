from django.urls import path
from . import views

urlpatterns = [path("", views.index), path("firma/<int:cid>/", views.workspace, name="workspace"),
               path("firma/<int:cid>/siparis/<int:oid>/", views.workspace, name="order"),
               path("firma/<int:cid>/yeni/", views.create, name="create"),
               path("firma/<int:cid>/siparis/<int:oid>/islem/", views.change, name="change")]

urlpatterns += [
    path("firma/<int:cid>/stok/", views.stock, name="stock"),
    path("firma/<int:cid>/is-emirleri/", views.jobs, name="jobs"),
]

from . import planning_views as pv
urlpatterns += [
    path("firma/<int:cid>/urunler/", pv.catalog, name="catalog"),
    path("firma/<int:cid>/planlama/", pv.planning, name="planning"),
    path("firma/<int:cid>/planlama/<int:oid>/", pv.planning, name="plan_order"),
    path("firma/<int:cid>/planlama/<int:oid>/islem/", pv.plan_action, name="plan_action"),
    path("firma/<int:cid>/siparis/<int:oid>/gonder/", pv.submit, name="submit_planning"),
    path("firma/<int:cid>/siparis/<int:oid>/detay/", pv.order_details, name="order_details"),
    path("firma/<int:cid>/dosya/<int:aid>/", pv.download, name="download"),
    path("firma/<int:cid>/satin-alma/", pv.purchasing, name="purchasing"),
    path("firma/<int:cid>/satin-alma/<int:pid>/", pv.purchase_action, name="purchase_action"),
    path("firma/<int:cid>/kaliphane/", pv.moldshop, name="moldshop"),
    path("firma/<int:cid>/kaliphane/<int:mid>/", pv.mold_action, name="mold_action"),
]
