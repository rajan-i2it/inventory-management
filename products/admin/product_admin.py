"""
Product and InventoryRecord admin configuration.

InventoryRecord is surfaced as a stacked inline inside ProductAdmin so both
the product and its stock record can be managed from a single page.
"""

from django.contrib import admin

from products.models.product import Product
from products.models.inventory import InventoryRecord


class InventoryRecordInline(admin.StackedInline):
    """
    Inline editor for the InventoryRecord attached to a Product.

    can_delete is False — the record is created automatically via the
    post_save signal and should never be orphaned by an admin action.
    """

    model = InventoryRecord
    can_delete = False
    extra = 0
    readonly_fields = ["last_restocked_at", "created_at", "updated_at"]

    fieldsets = (
        ("Stock levels", {
            "fields": ("quantity_on_hand", "reorder_threshold", "reorder_quantity"),
        }),
        ("Timestamps", {
            "fields": ("last_restocked_at", "created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """
    Admin interface for the Product model.

    list_select_related pre-fetches category and supplier in a single JOIN so
    the list page does not issue N+1 queries for those columns.
    """

    inlines = [InventoryRecordInline]

    # ------------------------------------------------------------------ list
    list_display = [
        "name", "sku", "category",
        "unit_price", "unit_of_measure", "is_active", "created_at",
    ]
    list_filter = ["is_active", "category", "unit_of_measure"]
    search_fields = ["name", "sku"]
    ordering = ["name"]
    list_select_related = ["category"]

    # ----------------------------------------------------------- detail view
    readonly_fields = ["created_at", "updated_at"]

    fieldsets = (
        ("Product info", {
            "fields": ("name", "sku", "description", "category", "supplier", "is_active"),
        }),
        ("Pricing & units", {
            "fields": ("unit_price", "cost_price", "unit_of_measure"),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )
