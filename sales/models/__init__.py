"""Sales models package."""

from sales.models.order import SalesOrder
from sales.models.order_item import OrderItem

__all__ = ["SalesOrder", "OrderItem"]
