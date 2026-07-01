"""
Inventory selectors.

Read-only ORM queries for the InventoryRecord model.
No business logic lives here — only data retrieval.
"""

from django.db.models import QuerySet, F

from products.models.inventory import InventoryRecord
from products.exceptions.product_exceptions import ProductNotFoundError


class InventorySelector:
    """Read-only query helpers for InventoryRecord retrieval."""

    @staticmethod
    def get_inventory_by_product(product_id: int) -> InventoryRecord:
        """
        Return the InventoryRecord for a given product with the product
        pre-fetched.

        Raises:
            ProductNotFoundError: If no inventory record exists for the
                                  given product ID (implies product not found).
        """
        try:
            return (
                InventoryRecord.objects
                .select_related("product")
                .get(product_id=product_id)
            )
        except InventoryRecord.DoesNotExist:
            raise ProductNotFoundError()

    @staticmethod
    def get_low_stock_products() -> QuerySet:
        """
        Return InventoryRecords where quantity_on_hand is at or below
        the product's reorder_threshold.

        Uses an F() expression so the comparison is done entirely in the
        database — no Python-side filtering.
        """
        return (
            InventoryRecord.objects
            .select_related("product", "product__category")
            .filter(quantity_on_hand__lte=F("reorder_threshold"))
            .order_by("quantity_on_hand")
        )
