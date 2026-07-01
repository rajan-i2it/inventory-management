"""Sales permissions package."""

from sales.permissions.order_permissions import CanManageSalesOrders, CanFulfilOrders

__all__ = ["CanManageSalesOrders", "CanFulfilOrders"]
