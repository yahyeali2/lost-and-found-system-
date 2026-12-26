from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("browse/", views.browse_items, name="browse_items"),
    path("items/<int:pk>/", views.item_detail, name="item_detail"),
    path("report/lost/", views.report_lost, name="report_lost"),
    path("report/found/", views.report_found, name="report_found"),
    path("my-reports/", views.my_reports, name="my_reports"),
    path("items/<int:pk>/edit/", views.edit_item, name="edit_item"),
    path("items/<int:pk>/delete/", views.delete_confirm, name="delete_confirm"),
    path("items/<int:pk>/delete/confirm/", views.delete_item, name="delete_item"),
    path("items/<int:pk>/status/", views.update_item_status, name="update_item_status"),
]
