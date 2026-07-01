"""
Sales order selectors.

Read-only ORM queries for SalesOrder and OrderItem.
No business logic lives here — only data retrieval.
"""

from django.db.models import QuerySet

from sales.models.order import SalesOrder
from sales.exceptions.order_exceptions import OrderNotFoundError


class SalesOrderSelector:
    """Read-only query helpers for SalesOrder retrieval."""

    @staticmethod
    def get_order_by_id(order_id: int) -> SalesOrder:
        """
        Return a SalesOrder by primary key with created_by and all line
        items (plus each item's product) pre-fetched in two extra queries.

        Raises:
            OrderNotFoundError: If no order with the given ID exists.
        """
        try:
            return (
                SalesOrder.objects
                .select_related("created_by")
                .prefetch_related("items__product")
                .get(pk=order_id)
            )
        except SalesOrder.DoesNotExist:
            raise OrderNotFoundError()

    @staticmethod
    def get_order_by_number(order_number: str) -> SalesOrder:
        """
        Return a SalesOrder by its human-readable order number with
        created_by and all line items pre-fetched.

        Raises:
            OrderNotFoundError: If no order with the given number exists.
        """
        try:
            return (
                SalesOrder.objects
                .select_related("created_by")
                .prefetch_related("items__product")
                .get(order_number=order_number)
            )
        except SalesOrder.DoesNotExist:
            raise OrderNotFoundError()

    @staticmethod
    def get_all_orders() -> QuerySet:
        """
        Return a base QuerySet of all sales orders with created_by pre-fetched,
        newest first.

        The view layer applies DRF filter backends (status, search, ordering)
        and pagination on top of this QuerySet.
        """
        return (
            SalesOrder.objects
            .select_related("created_by")
            .order_by("-created_at")
        )

    @staticmethod
    def get_orders_by_status(status: str) -> QuerySet:
        """Return all orders with the given status, newest first."""
        return (
            SalesOrder.objects
            .select_related("created_by")
            .filter(status=status)
            .order_by("-created_at")
        )

    @staticmethod
    def get_orders_by_user(user_id: int) -> QuerySet:
        """Return all orders created by a specific user, newest first."""
        return (
            SalesOrder.objects
            .select_related("created_by")
            .filter(created_by_id=user_id)
            .order_by("-created_at")
        )
