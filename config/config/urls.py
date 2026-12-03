from django.contrib import admin
from django.urls import path

from payments import views

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/orders/", views.create_order, name="create_order"),
    path("api/orders/<str:order_id>/status/", views.order_status, name="order_status"),
    path("pay/<str:order_id>/", views.pay_page, name="pay_page"),
    path("cron/check/", views.cron_check, name="cron_check"),
    path("health/", views.health, name="health"),
]
