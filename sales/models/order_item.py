"""
OrderItem model.

A single line item within a SalesOrder, linking a product with quantity and price.
"""

from decimal import Decimal

from django.db import models
from django.core.validators import MinValueValidator

from common.models import BaseModel


class OrderItem(BaseModel):
    """
    A line item in a sales order.

    order      — the parent order; line items are deleted when the order is deleted.
    product    — the product being sold; SET_NULL so the line item record survives
                 if the product is later archived or deleted.
    quantity   — number of units sold.
    unit_price — snapshot of the product's unit_price at the time the order was
                 created. Stored separately so historical orders remain accurate
                 even if the product's price changes later.
    subtotal   — computed property (quantity × unit_price); not stored in the DB.
    """

    order = models.ForeignKey(
        "sales.SalesOrder",
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        db_table = "sales_order_item"
        verbose_name = "Order Item"
        verbose_name_plural = "Order Items"
        constraints = [
            models.UniqueConstraint(
                fields=["order", "product"],
                name="unique_product_per_sales_order",
            )
        ]

    def __str__(self) -> str:
        product_sku = self.product.sku if self.product else "N/A"
        return f"{self.order.order_number} — {product_sku} x{self.quantity}"

    @property
    def subtotal(self) -> Decimal:
        """Sale value of this line: unit_price × quantity."""
        return self.unit_price * self.quantity
