"""
Supplier model.

Represents a vendor / product supplier in the inventory system.
Products reference suppliers via a nullable FK so products can exist
before a supplier is assigned and are preserved if a supplier is removed.
"""

from django.db import models

from common.models import BaseModel


class Supplier(BaseModel):
    """
    A vendor that supplies products to the business.

    name    — unique trading name of the supplier.
    email   — primary business e-mail; unique so it can be used for lookups.
    phone   — contact phone number.
    address — free-text mailing / delivery address.
    website — optional URL for the supplier's web presence.
    is_active — soft-delete flag; inactive suppliers are hidden from normal
                queries but preserved for historical order references.
    """

    name = models.CharField(max_length=200, unique=True)
    email = models.EmailField(unique=True, blank=True, default="")
    phone = models.CharField(max_length=30, blank=True, default="")
    address = models.TextField(blank=True, default="")
    website = models.URLField(max_length=255, blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "suppliers_supplier"
        verbose_name = "Supplier"
        verbose_name_plural = "Suppliers"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
