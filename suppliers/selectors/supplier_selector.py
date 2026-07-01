"""
Supplier selectors.

Read-only ORM queries for Supplier and SupplierContact.
No business logic lives here — only data retrieval.
"""

from django.db.models import QuerySet

from suppliers.models.supplier import Supplier
from suppliers.models.contact import SupplierContact
from suppliers.exceptions.supplier_exceptions import SupplierNotFoundError, ContactNotFoundError


class SupplierSelector:
    """Read-only query helpers for Supplier and SupplierContact retrieval."""

    @staticmethod
    def get_supplier_by_id(supplier_id: int) -> Supplier:
        """
        Return a Supplier by primary key with its contacts pre-fetched.

        Raises:
            SupplierNotFoundError: If no supplier with the given ID exists.
        """
        try:
            return (
                Supplier.objects
                .prefetch_related("contacts")
                .get(pk=supplier_id)
            )
        except Supplier.DoesNotExist:
            raise SupplierNotFoundError()

    @staticmethod
    def get_all_suppliers() -> QuerySet:
        """
        Return a base QuerySet of all suppliers ordered by name.

        The view layer applies DjangoFilterBackend (is_active, search)
        and pagination on top of this QuerySet.
        """
        return Supplier.objects.order_by("name")

    @staticmethod
    def get_contacts_for_supplier(supplier_id: int) -> QuerySet:
        """
        Return all contacts for a supplier, primary contact first.

        Raises:
            SupplierNotFoundError: If no supplier with the given ID exists.
        """
        if not Supplier.objects.filter(pk=supplier_id).exists():
            raise SupplierNotFoundError()
        return (
            SupplierContact.objects
            .filter(supplier_id=supplier_id)
            .order_by("-is_primary", "last_name", "first_name")
        )

    @staticmethod
    def get_contact_by_id(contact_id: int) -> SupplierContact:
        """
        Return a SupplierContact by primary key with its supplier pre-fetched.

        Raises:
            ContactNotFoundError: If no contact with the given ID exists.
        """
        try:
            return SupplierContact.objects.select_related("supplier").get(pk=contact_id)
        except SupplierContact.DoesNotExist:
            raise ContactNotFoundError()

    @staticmethod
    def name_exists(name: str, exclude_id: int = None) -> bool:
        """Return True if the supplier name is already in use (case-insensitive)."""
        qs = Supplier.objects.filter(name__iexact=name)
        if exclude_id is not None:
            qs = qs.exclude(pk=exclude_id)
        return qs.exists()

    @staticmethod
    def email_exists(email: str, exclude_id: int = None) -> bool:
        """Return True if the supplier email is already in use (case-insensitive)."""
        qs = Supplier.objects.filter(email__iexact=email)
        if exclude_id is not None:
            qs = qs.exclude(pk=exclude_id)
        return qs.exists()
