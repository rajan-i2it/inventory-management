"""
Supplier service.

All write operations for Supplier and SupplierContact live here.
Views call this service; the service calls selectors for lookups.
"""

import logging

from django.db import transaction

from suppliers.models.supplier import Supplier
from suppliers.models.contact import SupplierContact
from suppliers.selectors.supplier_selector import SupplierSelector
from suppliers.exceptions.supplier_exceptions import (
    SupplierAlreadyExistsError,
    ContactNotFoundError,
)

logger = logging.getLogger("suppliers")


class SupplierService:
    """Business logic for supplier and contact management."""

    # ------------------------------------------------------------------
    # Supplier operations
    # ------------------------------------------------------------------

    @staticmethod
    def create_supplier(data: dict) -> Supplier:
        """
        Create a new supplier.

        Name and email uniqueness are checked here (case-insensitive) in
        addition to the serializer layer so the service remains safe when
        called outside an HTTP request.

        Args:
            data: Validated data from SupplierCreateSerializer.

        Returns:
            The newly created Supplier instance.

        Raises:
            SupplierAlreadyExistsError: If name or email is already taken.
        """
        if SupplierSelector.name_exists(data["name"]):
            raise SupplierAlreadyExistsError("A supplier with this name already exists.")

        email = data.get("email", "")
        if email and SupplierSelector.email_exists(email):
            raise SupplierAlreadyExistsError("A supplier with this email already exists.")

        supplier = Supplier.objects.create(**data)
        logger.info("Supplier created | id=%s name='%s'", supplier.pk, supplier.name)
        return supplier

    @staticmethod
    def update_supplier(supplier_id: int, data: dict) -> Supplier:
        """
        Update an existing supplier.

        Only supplied fields are written. Name and email uniqueness are
        re-validated excluding the supplier's own record.

        Args:
            supplier_id: PK of the supplier to update.
            data:        Validated partial data from SupplierUpdateSerializer.

        Returns:
            The updated Supplier instance (with contacts pre-fetched).

        Raises:
            SupplierNotFoundError:     If no supplier with the given ID exists.
            SupplierAlreadyExistsError: If name or email collides with another record.
        """
        supplier = SupplierSelector.get_supplier_by_id(supplier_id)

        if "name" in data and SupplierSelector.name_exists(data["name"], exclude_id=supplier_id):
            raise SupplierAlreadyExistsError("A supplier with this name already exists.")

        email = data.get("email", "")
        if email and SupplierSelector.email_exists(email, exclude_id=supplier_id):
            raise SupplierAlreadyExistsError("A supplier with this email already exists.")

        for field, value in data.items():
            setattr(supplier, field, value)

        supplier.save(update_fields=list(data.keys()) + ["updated_at"])
        return SupplierSelector.get_supplier_by_id(supplier_id)

    @staticmethod
    def deactivate_supplier(supplier_id: int) -> Supplier:
        """
        Soft-deactivate a supplier by setting is_active=False.

        The supplier record and its purchase order history are preserved.

        Args:
            supplier_id: PK of the supplier to deactivate.

        Returns:
            The updated Supplier instance.

        Raises:
            SupplierNotFoundError: If no supplier with the given ID exists.
        """
        supplier = SupplierSelector.get_supplier_by_id(supplier_id)
        supplier.is_active = False
        supplier.save(update_fields=["is_active", "updated_at"])
        logger.info("Supplier deactivated | id=%s", supplier_id)
        return supplier

    # ------------------------------------------------------------------
    # Contact operations
    # ------------------------------------------------------------------

    @staticmethod
    def add_contact(supplier_id: int, contact_data: dict) -> SupplierContact:
        """
        Add a contact person to a supplier.

        When is_primary=True, all existing primary contacts for the supplier
        are demoted first so there is always exactly one primary contact.

        Args:
            supplier_id:  PK of the owning supplier.
            contact_data: Validated data from SupplierContactWriteSerializer.

        Returns:
            The newly created SupplierContact instance.

        Raises:
            SupplierNotFoundError: If no supplier with the given ID exists.
        """
        supplier = SupplierSelector.get_supplier_by_id(supplier_id)

        with transaction.atomic():
            if contact_data.get("is_primary"):
                SupplierContact.objects.filter(
                    supplier=supplier, is_primary=True
                ).update(is_primary=False)
            contact = SupplierContact.objects.create(supplier=supplier, **contact_data)

        return contact

    @staticmethod
    def remove_contact(contact_id: int) -> None:
        """
        Remove a contact from its supplier.

        Args:
            contact_id: PK of the contact to delete.

        Raises:
            ContactNotFoundError: If no contact with the given ID exists.
        """
        contact = SupplierSelector.get_contact_by_id(contact_id)
        contact.delete()

    @staticmethod
    def set_primary_contact(contact_id: int) -> SupplierContact:
        """
        Promote a contact to primary, demoting any existing primary contact.

        Args:
            contact_id: PK of the contact to promote.

        Returns:
            The updated SupplierContact instance.

        Raises:
            ContactNotFoundError: If no contact with the given ID exists.
        """
        contact = SupplierSelector.get_contact_by_id(contact_id)

        with transaction.atomic():
            SupplierContact.objects.filter(
                supplier=contact.supplier, is_primary=True
            ).update(is_primary=False)
            contact.is_primary = True
            contact.save(update_fields=["is_primary", "updated_at"])

        return contact
