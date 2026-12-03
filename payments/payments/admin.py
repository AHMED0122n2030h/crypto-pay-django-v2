from django.contrib import admin

from .models import Meta, Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "base_amount", "unique_amount", "status", "reference", "note", "txid")
    list_filter = ("status",)
    search_fields = ("id", "reference", "note", "txid")
    readonly_fields = ("txid", "from_address", "paid_at")


admin.site.register(Meta)
