"""
Product model.

Core entity representing a stockable item in the inventory.
"""

from django.db import models
from django.core.validators import MinValueValidator

from common.models import BaseModel


class Product(BaseModel):
    """
    A product in the inventory catalogue.

    supplier is nullable so products can be created before a supplier
    is assigned, and SET_NULL on delete preserves the product record
    when a supplier is removed.
    """

    class UnitOfMeasure(models.TextChoices):
        PIECE = "pcs", "Piece"
        KILOGRAM = "kg", "Kilogram"
        GRAM = "g", "Gram"
        LITRE = "litre", "Litre"
        MILLILITRE = "ml", "Millilitre"
        BOX = "box", "Box"
        DOZEN = "dozen", "Dozen"
        METRE = "m", "Metre"

    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=50, unique=True, db_index=True)
    description = models.TextField(blank=True, default="")
    category = models.ForeignKey(
        "products.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    supplier = models.ForeignKey(
        "suppliers.Supplier",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    cost_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    unit_of_measure = models.CharField(
        max_length=10,
        choices=UnitOfMeasure.choices,
        default=UnitOfMeasure.PIECE,
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "products_product"
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.sku})"
