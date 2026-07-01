"""
SalesOrder and OrderItem admin configuration.

OrderItem is surfaced as a tabular inline inside SalesOrderAdmin so all
line items can be reviewed from a single page.

Once an order moves out of DRAFT all fields become read-only to preserve
the integrity of the audit trail — status transitions must go through the API.
"""

from django.contrib import admin

from sales.models.order import SalesOrder
from sales.models.order_item import OrderItem
from common.constants.order_constants import OrderStatus


# ---------------------------------------------------------------------------
# OrderItem inline
# ---------------------------------------------------------------------------

class OrderItemInline(admin.TabularInline):
    """
    Inline viewer for line items on a SalesOrder.

    unit_price is always read-only — it is a price snapshot captured at order
    creation time and must never be changed manually.
    All other item fields are locked once the order leaves DRAFT status.
    """

    model = OrderItem
    extra = 0
    readonly_fields = ["unit_price", "subtotal_display", "created_at", "updated_at"]
    fields = [
        "product", "quantity", "unit_price", "subtotal_display",
        "created_at", "updated_at",
    ]

    def get_readonly_fields(self, request, obj=None):
        """Lock every item field once the parent order is no longer in DRAFT."""
        if obj and obj.status != OrderStatus.DRAFT:
            non_relation_fields = [
                f.name for f in self.model._meta.get_fields()
                if hasattr(f, "name") and not f.is_relation
            ]
            return non_relation_fields + ["subtotal_display"]
        return self.readonly_fields

    @admin.display(description="Subtotal")
    def subtotal_display(self, obj: OrderItem):
        """Computed line subtotal (unit_price × quantity)."""
        if obj.pk:
            return f"{obj.subtotal:.2f}"
        return "—"


# ---------------------------------------------------------------------------
# SalesOrder admin
# ---------------------------------------------------------------------------

@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    """
    Admin interface for the SalesOrder model.

    order_number, status, total_amount, all lifecycle timestamps, and
    created_by are always read-only — they are managed by SalesOrderService,
    not edited directly. All remaining header fields are locked once the
    order leaves DRAFT to protect the historical record.
    """

    inlines = [OrderItemInline]

    # ------------------------------------------------------------------ list
    list_display = [
        "order_number", "status", "created_by",
        "total_amount_display", "items_count", "created_at",
    ]
    list_filter = ["status"]
    search_fields = ["order_number", "created_by__email"]
    ordering = ["-created_at"]
    list_select_related = ["created_by"]
    date_hierarchy = "created_at"

    # ----------------------------------------------------------- detail view
    readonly_fields = [
        "order_number", "status", "created_by",
        "total_amount", "confirmed_at", "fulfilled_at", "cancelled_at",
        "created_at", "updated_at",
    ]

    fieldsets = (
        ("Order info", {
            "fields": ("order_number", "created_by", "status"),
        }),
        ("Details", {
            "fields": ("notes", "total_amount"),
        }),
        ("Lifecycle", {
            "fields": ("confirmed_at", "fulfilled_at", "cancelled_at"),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    def get_readonly_fields(self, request, obj=None):
        """
        Lock all editable header fields when the order is no longer in DRAFT.

        The fields listed in readonly_fields are always locked.
        notes is the only header field that remains editable in DRAFT.
        """
        always_readonly = [
            "order_number", "status", "created_by",
            "total_amount", "confirmed_at", "fulfilled_at", "cancelled_at",
            "created_at", "updated_at",
        ]
        if obj and obj.status != OrderStatus.DRAFT:
            return always_readonly + ["notes"]
        return always_readonly

    # ------------------------------------------------------------------
    # Custom list columns
    # ------------------------------------------------------------------

    @admin.display(description="Total")
    def total_amount_display(self, obj: SalesOrder) -> str:
        """Formatted total_amount for the list view."""
        return f"{obj.total_amount:.2f}"

    @admin.display(description="Items")
    def items_count(self, obj: SalesOrder) -> int:
        """Number of line items on this order."""
        return obj.items.count()
