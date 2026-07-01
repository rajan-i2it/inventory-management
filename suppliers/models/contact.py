"""
SupplierContact model.

Stores one or more human contacts at a supplier organisation.
Exactly one contact per supplier may be flagged as primary; this
constraint is enforced at the service layer so we can provide a
meaningful error message rather than a DB integrity error.
"""

from django.db import models

from common.models import BaseModel


class SupplierContact(BaseModel):
    """
    A contact person at a supplier organisation.

    supplier   — the owning supplier; deleted when the supplier is deleted.
    first_name / last_name — the contact's full name.
    email      — direct e-mail; optional but useful for purchase-order comms.
    phone      — direct phone number.
    is_primary — flags the main point of contact for this supplier.
                 Only one contact per supplier should have this set to True;
                 the service enforces the uniqueness constraint.
    """

    supplier = models.ForeignKey(
        "suppliers.Supplier",
        on_delete=models.CASCADE,
        related_name="contacts",
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=30, blank=True, default="")
    is_primary = models.BooleanField(default=False)

    class Meta:
        db_table = "suppliers_supplier_contact"
        verbose_name = "Supplier Contact"
        verbose_name_plural = "Supplier Contacts"
        ordering = ["-is_primary", "last_name", "first_name"]

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name} ({self.supplier.name})"

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"
