"""
InventoryRecord model.

Tracks current stock levels for each product.
One record per product, created automatically via post_save signal.
"""

from django.db import models
from django.core.validators import MinValueValidator

from common.models import BaseModel


class InventoryRecord(BaseModel):
    """
    Current stock state for a single product.

    quantity_on_hand — live count of units in stock.
    reorder_threshold — when stock falls to or below this value a restock is needed.
    reorder_quantity  — suggested quantity to order when restocking.
    last_restocked_at — timestamp of the most recent positive stock adjustment.
    """

    product = models.OneToOneField(
        "products.Product",
        on_delete=models.CASCADE,
        related_name="inventory",
    )
    quantity_on_hand = models.PositiveIntegerField(default=0)
    reorder_threshold = models.PositiveIntegerField(
        default=10,
        validators=[MinValueValidator(0)],
    )
    reorder_quantity = models.PositiveIntegerField(
        default=50,
        validators=[MinValueValidator(1)],
    )
    last_restocked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "products_inventory_record"
        verbose_name = "Inventory Record"
        verbose_name_plural = "Inventory Records"

    def __str__(self) -> str:
        return f"Inventory({self.product.sku}: {self.quantity_on_hand})"
