"""
PurchaseOrder and PurchaseOrderItem admin configuration.

PurchaseOrderItem is surfaced as a tabular inline inside PurchaseOrderAdmin.
Once an order moves out of DRAFT all fields become read-only to preserve
the integrity of the audit trail — status transitions must go through the API.
"""

from django.contrib import admin

from suppliers.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from common.constants.purchase_order_constants import PurchaseOrderStatus


class PurchaseOrderItemInline(admin.TabularInline):
    """
    Inline editor for line items on a PurchaseOrder.

    quantity_received is always read-only — it is set by the service when
    the order is received and must not be changed manually.
    """

    model = PurchaseOrderItem
    extra = 0
    readonly_fields = ["quantity_received", "created_at", "updated_at"]
    fields = [
        "product", "quantity_ordered", "unit_cost",
        "quantity_received", "created_at", "updated_at",
    ]

    def get_readonly_fields(self, request, obj=None):
        """Lock all item fields once the order is no longer in DRAFT."""
        if obj and obj.status != PurchaseOrderStatus.DRAFT:
            return [f.name for f in self.model._meta.get_fields()
                    if hasattr(f, "name") and not f.is_relation]
        return self.readonly_fields


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    """
    Admin interface for the PurchaseOrder model.

    order_number and status are always read-only — they are controlled by
    PurchaseOrderService, not edited directly. All remaining fields are locked
    once the order leaves DRAFT status to protect historical data.
    """

    inlines = [PurchaseOrderItemInline]

    # ------------------------------------------------------------------ list
    list_display = [
        "order_number", "supplier", "status",
        "expected_delivery_date", "items_count", "created_at",
    ]
    list_filter = ["status", "supplier"]
    search_fields = ["order_number", "supplier__name"]
    ordering = ["-created_at"]
    list_select_related = ["supplier"]
    date_hierarchy = "created_at"

    # ----------------------------------------------------------- detail view
    readonly_fields = ["order_number", "status", "created_at", "updated_at"]

    fieldsets = (
        ("Order info", {
            "fields": ("order_number", "supplier", "status"),
        }),
        ("Details", {
            "fields": ("expected_delivery_date", "notes"),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    def get_readonly_fields(self, request, obj=None):
        """
        Lock all header fields when the order is no longer in DRAFT.

        order_number and status are always read-only regardless of state.
        """
        always_readonly = ["order_number", "status", "created_at", "updated_at"]
        if obj and obj.status != PurchaseOrderStatus.DRAFT:
            return always_readonly + ["supplier", "expected_delivery_date", "notes"]
        return always_readonly

    # ------------------------------------------------------------------
    # Custom list columns
    # ------------------------------------------------------------------

    @admin.display(description="Items")
    def items_count(self, obj: PurchaseOrder) -> int:
        """Number of line items on this order."""
        return obj.items.count()
