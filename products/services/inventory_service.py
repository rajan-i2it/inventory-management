"""
Inventory service.

All write operations for the InventoryRecord model live here.
"""

import logging

from django.db import transaction
from django.utils.timezone import now

from products.models.inventory import InventoryRecord
from products.selectors.inventory_selector import InventorySelector
from products.exceptions.product_exceptions import InsufficientStockError, ProductNotFoundError

logger = logging.getLogger("products")


class InventoryService:
    """Business logic for inventory stock management."""

    @staticmethod
    def adjust_stock(product_id: int, quantity_delta: int, reason: str) -> InventoryRecord:
        """
        Adjust the stock level for a product atomically.

        select_for_update() locks the inventory row for the duration of the
        transaction, preventing concurrent adjustments from producing an
        incorrect final count (lost-update anomaly).

        Args:
            product_id:     PK of the product whose stock is being adjusted.
            quantity_delta: Units to add (positive) or remove (negative).
            reason:         Human-readable reason recorded in the application log.

        Returns:
            The updated InventoryRecord instance.

        Raises:
            ProductNotFoundError:  If no inventory record exists for the product.
            InsufficientStockError: If the adjustment would drive stock below zero.
        """
        with transaction.atomic():
            try:
                record = (
                    InventoryRecord.objects
                    .select_for_update()
                    .get(product_id=product_id)
                )
            except InventoryRecord.DoesNotExist:
                raise ProductNotFoundError()

            new_quantity = record.quantity_on_hand + quantity_delta

            if new_quantity < 0:
                raise InsufficientStockError()

            record.quantity_on_hand = new_quantity

            update_fields = ["quantity_on_hand", "updated_at"]

            if quantity_delta > 0:
                record.last_restocked_at = now()
                update_fields.append("last_restocked_at")

            record.save(update_fields=update_fields)

        logger.info(
            "Stock adjusted | product_id=%s delta=%s reason='%s' new_qty=%s",
            product_id,
            quantity_delta,
            reason,
            record.quantity_on_hand,
        )

        return record

    @staticmethod
    def check_low_stock() -> "QuerySet":
        """
        Return all InventoryRecords where quantity_on_hand <= reorder_threshold.

        Delegates entirely to the selector — no business logic required here.
        """
        return InventorySelector.get_low_stock_products()
