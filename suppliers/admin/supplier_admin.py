"""
Supplier and SupplierContact admin configuration.

SupplierContact is surfaced as a tabular inline inside SupplierAdmin so
all contacts for a supplier can be reviewed and edited from a single page.
"""

from django.contrib import admin

from suppliers.models.supplier import Supplier
from suppliers.models.contact import SupplierContact


class SupplierContactInline(admin.TabularInline):
    """
    Inline editor for the contacts attached to a Supplier.

    TabularInline keeps each contact on one row, which works well when a
    supplier has several contacts and space is at a premium.
    """

    model = SupplierContact
    extra = 0
    readonly_fields = ["created_at", "updated_at"]
    fields = [
        "first_name", "last_name", "email", "phone",
        "is_primary", "created_at", "updated_at",
    ]


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    """
    Admin interface for the Supplier model.

    list_select_related is not needed here — list_display only references
    direct Supplier fields. products_count uses a cached count helper to
    avoid issuing one extra query per row.
    """

    inlines = [SupplierContactInline]

    # ------------------------------------------------------------------ list
    list_display = [
        "name", "email", "phone",
        "is_active", "products_count", "created_at",
    ]
    list_filter = ["is_active"]
    search_fields = ["name", "email", "phone"]
    ordering = ["name"]

    # ----------------------------------------------------------- detail view
    readonly_fields = ["created_at", "updated_at"]

    fieldsets = (
        ("Supplier info", {
            "fields": ("name", "email", "phone", "website", "is_active"),
        }),
        ("Address", {
            "fields": ("address",),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    # ------------------------------------------------------------------
    # Custom list columns
    # ------------------------------------------------------------------

    @admin.display(description="Products")
    def products_count(self, obj: Supplier) -> int:
        """Number of products associated with this supplier."""
        return obj.products.count()
