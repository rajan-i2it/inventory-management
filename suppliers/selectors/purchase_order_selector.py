"""
Purchase order selectors.

Read-only ORM queries for PurchaseOrder and PurchaseOrderItem.
No business logic lives here — only data retrieval.
"""

from django.db.models import QuerySet

from suppliers.models.purchase_order import PurchaseOrder
from suppliers.exceptions.supplier_exceptions import PurchaseOrderNotFoundError


class PurchaseOrderSelector:
    """Read-only query helpers for PurchaseOrder retrieval."""

    @staticmethod
    def get_order_by_id(order_id: int) -> PurchaseOrder:
        """
        Return a PurchaseOrder by primary key with supplier and all line
        items (plus each item's product) pre-fetched in two extra queries.

        Raises:
            PurchaseOrderNotFoundError: If no order with the given ID exists.
        """
        try:
            return (
                PurchaseOrder.objects
                .select_related("supplier")
                .prefetch_related("items__product")
                .get(pk=order_id)
            )
        except PurchaseOrder.DoesNotExist:
            raise PurchaseOrderNotFoundError()

    @staticmethod
    def get_all_orders() -> QuerySet:
        """
        Return a base QuerySet of all purchase orders with supplier pre-fetched.

        The view layer applies filter backends (status, supplier, search)
        and pagination on top of this QuerySet.
        """
        return (
            PurchaseOrder.objects
            .select_related("supplier")
            .order_by("-created_at")
        )

    @staticmethod
    def get_orders_by_supplier(supplier_id: int) -> QuerySet:
        """Return all purchase orders for a specific supplier, newest first."""
        return (
            PurchaseOrder.objects
            .select_related("supplier")
            .filter(supplier_id=supplier_id)
            .order_by("-created_at")
        )
