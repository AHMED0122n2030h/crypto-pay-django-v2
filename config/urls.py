from django.contrib import admin
from django.http import HttpResponse
from django.urls import path

from payments import views


def home(request):
    return HttpResponse("<h1>Crypto Pay</h1><p>Service is running. USDT (TRC20) payment gateway.</p>")


urlpatterns = [
    path("", home, name="home"),
    path("django-admin/", admin.site.urls),
    path("api/orders/", views.create_order, name="create_order"),
    path("api/orders/<str:order_id>/status/", views.order_status, name="order_status"),
    path("pay/<str:order_id>/", views.pay_page, name="pay_page"),
    path("cron/check/", views.cron_check, name="cron_check"),
    path("health/", views.health, name="health"),
]
