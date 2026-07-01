"""
Unit tests for SupplierService and PurchaseOrderService.

Each test exercises one service method in isolation against the
in-memory SQLite test database (configured in testing.py).
"""

import pytest
from decimal import Decimal

from suppliers.services.supplier_service import SupplierService
from suppliers.services.purchase_order_service import PurchaseOrderService
from suppliers.models.supplier import Supplier
from suppliers.models.contact import SupplierContact
from suppliers.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from suppliers.exceptions.supplier_exceptions import (
    SupplierNotFoundError,
    SupplierAlreadyExistsError,
    ContactNotFoundError,
    PurchaseOrderNotFoundError,
    InvalidStatusTransitionError,
    OrderNotEditableError,
)
from products.models.inventory import InventoryRecord
from common.constants.purchase_order_constants import PurchaseOrderStatus


# ===========================================================================
# SupplierService.create_supplier
# ===========================================================================

@pytest.mark.django_db
class TestSupplierServiceCreate:
    """Tests for SupplierService.create_supplier()."""

    def test_create_returns_supplier_instance(self):
        supplier = SupplierService.create_supplier({"name": "Acme Corp"})
        assert isinstance(supplier, Supplier)
        assert supplier.pk is not None

    def test_create_persists_all_fields(self):
        supplier = SupplierService.create_supplier({
            "name": "Globex Inc",
            "email": "info@globex.com",
            "phone": "+1-555-0200",
            "address": "742 Evergreen Terrace",
            "website": "https://globex.com",
        })
        assert supplier.email == "info@globex.com"
        assert supplier.phone == "+1-555-0200"
        assert supplier.website == "https://globex.com"

    def test_create_is_active_by_default(self):
        supplier = SupplierService.create_supplier({"name": "NewCo"})
        assert supplier.is_active is True

    def test_create_duplicate_name_raises_already_exists(self, supplier):
        with pytest.raises(SupplierAlreadyExistsError):
            SupplierService.create_supplier({"name": supplier.name})

    def test_create_duplicate_name_is_case_insensitive(self, supplier):
        with pytest.raises(SupplierAlreadyExistsError):
            SupplierService.create_supplier({"name": supplier.name.lower()})

    def test_create_duplicate_email_raises_already_exists(self, supplier):
        with pytest.raises(SupplierAlreadyExistsError):
            SupplierService.create_supplier({
                "name": "Unique Name",
                "email": supplier.email,
            })

    def test_create_with_blank_email_skips_email_uniqueness_check(self):
        SupplierService.create_supplier({"name": "Co A", "email": ""})
        # Creating a second with blank email must not raise.
        supplier = SupplierService.create_supplier({"name": "Co B", "email": ""})
        assert supplier.pk is not None


# ===========================================================================
# SupplierService.update_supplier
# ===========================================================================

@pytest.mark.django_db
class TestSupplierServiceUpdate:
    """Tests for SupplierService.update_supplier()."""

    def test_update_name_is_persisted(self, supplier):
        updated = SupplierService.update_supplier(supplier.pk, {"name": "Acme Global"})
        assert updated.name == "Acme Global"

    def test_update_email_is_persisted(self, supplier):
        updated = SupplierService.update_supplier(supplier.pk, {"email": "new@acme.com"})
        assert updated.email == "new@acme.com"

    def test_update_is_active_to_false(self, supplier):
        updated = SupplierService.update_supplier(supplier.pk, {"is_active": False})
        assert updated.is_active is False

    def test_update_own_name_does_not_raise(self, supplier):
        updated = SupplierService.update_supplier(supplier.pk, {"name": supplier.name})
        assert updated.name == supplier.name

    def test_update_name_collision_raises_already_exists(self, supplier, second_supplier):
        with pytest.raises(SupplierAlreadyExistsError):
            SupplierService.update_supplier(supplier.pk, {"name": second_supplier.name})

    def test_update_email_collision_raises_already_exists(self, supplier, second_supplier):
        with pytest.raises(SupplierAlreadyExistsError):
            SupplierService.update_supplier(supplier.pk, {"email": second_supplier.email})

    def test_update_nonexistent_supplier_raises_not_found(self):
        with pytest.raises(SupplierNotFoundError):
            SupplierService.update_supplier(99999, {"name": "Ghost"})

    def test_partial_update_only_changes_supplied_fields(self, supplier):
        original_email = supplier.email
        SupplierService.update_supplier(supplier.pk, {"phone": "+1-999-0000"})
        supplier.refresh_from_db()
        assert supplier.email == original_email
        assert supplier.phone == "+1-999-0000"


# ===========================================================================
# SupplierService.deactivate_supplier
# ===========================================================================

@pytest.mark.django_db
class TestSupplierServiceDeactivate:
    """Tests for SupplierService.deactivate_supplier()."""

    def test_deactivate_sets_is_active_to_false(self, supplier):
        result = SupplierService.deactivate_supplier(supplier.pk)
        assert result.is_active is False

    def test_deactivate_persists_to_database(self, supplier):
        SupplierService.deactivate_supplier(supplier.pk)
        supplier.refresh_from_db()
        assert supplier.is_active is False

    def test_deactivate_does_not_delete_the_record(self, supplier):
        SupplierService.deactivate_supplier(supplier.pk)
        assert Supplier.objects.filter(pk=supplier.pk).exists()

    def test_deactivate_nonexistent_raises_not_found(self):
        with pytest.raises(SupplierNotFoundError):
            SupplierService.deactivate_supplier(99999)


# ===========================================================================
# SupplierService — contact management
# ===========================================================================

@pytest.mark.django_db
class TestSupplierServiceContacts:
    """Tests for add_contact, remove_contact, and set_primary_contact."""

    def test_add_contact_creates_contact_for_supplier(self, supplier):
        contact = SupplierService.add_contact(supplier.pk, {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@acme.com",
            "is_primary": False,
        })
        assert contact.pk is not None
        assert contact.supplier_id == supplier.pk

    def test_add_primary_contact_demotes_existing_primary(self, supplier, supplier_contact):
        # supplier_contact is already is_primary=True.
        SupplierService.add_contact(supplier.pk, {
            "first_name": "New",
            "last_name": "Primary",
            "is_primary": True,
        })
        supplier_contact.refresh_from_db()
        assert supplier_contact.is_primary is False

    def test_add_non_primary_does_not_demote_existing_primary(self, supplier, supplier_contact):
        SupplierService.add_contact(supplier.pk, {
            "first_name": "Side",
            "last_name": "Contact",
            "is_primary": False,
        })
        supplier_contact.refresh_from_db()
        assert supplier_contact.is_primary is True

    def test_remove_contact_deletes_contact(self, supplier_contact):
        contact_pk = supplier_contact.pk
        SupplierService.remove_contact(contact_pk)
        assert not SupplierContact.objects.filter(pk=contact_pk).exists()

    def test_remove_nonexistent_contact_raises_not_found(self):
        with pytest.raises(ContactNotFoundError):
            SupplierService.remove_contact(99999)

    def test_set_primary_contact_promotes_contact(self, supplier, second_contact):
        SupplierService.set_primary_contact(second_contact.pk)
        second_contact.refresh_from_db()
        assert second_contact.is_primary is True

    def test_set_primary_contact_demotes_previous_primary(
        self, supplier, supplier_contact, second_contact
    ):
        # supplier_contact is primary; set second_contact as primary.
        SupplierService.set_primary_contact(second_contact.pk)
        supplier_contact.refresh_from_db()
        assert supplier_contact.is_primary is False

    def test_set_primary_nonexistent_raises_not_found(self):
        with pytest.raises(ContactNotFoundError):
            SupplierService.set_primary_contact(99999)


# ===========================================================================
# PurchaseOrderService.create_order
# ===========================================================================

@pytest.mark.django_db
class TestPurchaseOrderServiceCreate:
    """Tests for PurchaseOrderService.create_order()."""

    def _items(self, product):
        return [{"product_id": product.pk, "quantity_ordered": 10, "unit_cost": Decimal("50.00")}]

    def test_create_returns_purchase_order_instance(self, supplier, product):
        order = PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": self._items(product),
        })
        assert isinstance(order, PurchaseOrder)
        assert order.pk is not None

    def test_create_status_is_draft(self, supplier, product):
        order = PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": self._items(product),
        })
        assert order.status == PurchaseOrderStatus.DRAFT

    def test_create_generates_order_number(self, supplier, product):
        order = PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": self._items(product),
        })
        assert order.order_number.startswith("PO-")

    def test_create_order_number_is_unique_per_call(self, supplier, product):
        order1 = PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": self._items(product),
        })
        order2 = PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": [{"product_id": product.pk, "quantity_ordered": 5, "unit_cost": Decimal("50.00")}],
        })
        assert order1.order_number != order2.order_number

    def test_create_persists_items(self, supplier, product):
        order = PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": self._items(product),
        })
        assert order.items.count() == 1
        item = order.items.first()
        assert item.quantity_ordered == 10

    def test_create_order_without_supplier_succeeds(self, product):
        order = PurchaseOrderService.create_order({
            "supplier_id": None,
            "items": self._items(product),
        })
        assert order.supplier is None


# ===========================================================================
# PurchaseOrderService.update_order
# ===========================================================================

@pytest.mark.django_db
class TestPurchaseOrderServiceUpdate:
    """Tests for PurchaseOrderService.update_order()."""

    def test_update_notes_is_persisted(self, draft_order):
        updated = PurchaseOrderService.update_order(draft_order.pk, {"notes": "Updated notes."})
        assert updated.notes == "Updated notes."

    def test_update_replaces_items_when_provided(self, draft_order, second_product):
        new_items = [{"product_id": second_product.pk, "quantity_ordered": 5, "unit_cost": Decimal("30.00")}]
        updated = PurchaseOrderService.update_order(draft_order.pk, {"items": new_items})
        assert updated.items.count() == 1
        assert updated.items.first().product_id == second_product.pk

    def test_update_without_items_preserves_existing_items(self, draft_order):
        original_count = draft_order.items.count()
        PurchaseOrderService.update_order(draft_order.pk, {"notes": "No items change."})
        assert draft_order.items.count() == original_count

    def test_update_sent_order_raises_order_not_editable(self, sent_order):
        with pytest.raises(OrderNotEditableError):
            PurchaseOrderService.update_order(sent_order.pk, {"notes": "Attempt."})

    def test_update_received_order_raises_order_not_editable(self, received_order):
        with pytest.raises(OrderNotEditableError):
            PurchaseOrderService.update_order(received_order.pk, {"notes": "Attempt."})

    def test_update_nonexistent_raises_not_found(self):
        with pytest.raises(PurchaseOrderNotFoundError):
            PurchaseOrderService.update_order(99999, {"notes": "Ghost."})


# ===========================================================================
# PurchaseOrderService — status transitions
# ===========================================================================

@pytest.mark.django_db
class TestPurchaseOrderServiceSend:
    """Tests for PurchaseOrderService.send_order()."""

    def test_send_draft_order_sets_status_to_sent(self, draft_order):
        order = PurchaseOrderService.send_order(draft_order.pk)
        assert order.status == PurchaseOrderStatus.SENT

    def test_send_persists_status_to_database(self, draft_order):
        PurchaseOrderService.send_order(draft_order.pk)
        draft_order.refresh_from_db()
        assert draft_order.status == PurchaseOrderStatus.SENT

    def test_send_sent_order_raises_invalid_transition(self, sent_order):
        with pytest.raises(InvalidStatusTransitionError):
            PurchaseOrderService.send_order(sent_order.pk)

    def test_send_received_order_raises_invalid_transition(self, received_order):
        with pytest.raises(InvalidStatusTransitionError):
            PurchaseOrderService.send_order(received_order.pk)

    def test_send_nonexistent_raises_not_found(self):
        with pytest.raises(PurchaseOrderNotFoundError):
            PurchaseOrderService.send_order(99999)


@pytest.mark.django_db
class TestPurchaseOrderServiceReceive:
    """Tests for PurchaseOrderService.receive_order()."""

    def test_receive_sent_order_sets_status_to_received(self, sent_order):
        order = PurchaseOrderService.receive_order(sent_order.pk)
        assert order.status == PurchaseOrderStatus.RECEIVED

    def test_receive_increments_inventory_quantity(self, sent_order, product):
        initial_qty = InventoryRecord.objects.get(product=product).quantity_on_hand
        item = sent_order.items.first()
        PurchaseOrderService.receive_order(sent_order.pk)
        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == initial_qty + item.quantity_ordered

    def test_receive_sets_quantity_received_on_each_item(self, sent_order):
        PurchaseOrderService.receive_order(sent_order.pk)
        for item in sent_order.items.all():
            item.refresh_from_db()
            assert item.quantity_received == item.quantity_ordered

    def test_receive_updates_last_restocked_at(self, sent_order, product):
        PurchaseOrderService.receive_order(sent_order.pk)
        record = InventoryRecord.objects.get(product=product)
        assert record.last_restocked_at is not None

    def test_receive_draft_order_raises_invalid_transition(self, draft_order):
        with pytest.raises(InvalidStatusTransitionError):
            PurchaseOrderService.receive_order(draft_order.pk)

    def test_receive_nonexistent_raises_not_found(self):
        with pytest.raises(PurchaseOrderNotFoundError):
            PurchaseOrderService.receive_order(99999)


@pytest.mark.django_db
class TestPurchaseOrderServiceCancel:
    """Tests for PurchaseOrderService.cancel_order()."""

    def test_cancel_draft_order_sets_status_to_cancelled(self, draft_order):
        order = PurchaseOrderService.cancel_order(draft_order.pk)
        assert order.status == PurchaseOrderStatus.CANCELLED

    def test_cancel_sent_order_sets_status_to_cancelled(self, sent_order):
        order = PurchaseOrderService.cancel_order(sent_order.pk)
        assert order.status == PurchaseOrderStatus.CANCELLED

    def test_cancel_received_order_raises_invalid_transition(self, received_order):
        with pytest.raises(InvalidStatusTransitionError):
            PurchaseOrderService.cancel_order(received_order.pk)

    def test_cancel_already_cancelled_raises_invalid_transition(self, draft_order):
        PurchaseOrderService.cancel_order(draft_order.pk)
        with pytest.raises(InvalidStatusTransitionError):
            PurchaseOrderService.cancel_order(draft_order.pk)

    def test_cancel_persists_status_to_database(self, draft_order):
        PurchaseOrderService.cancel_order(draft_order.pk)
        draft_order.refresh_from_db()
        assert draft_order.status == PurchaseOrderStatus.CANCELLED

    def test_cancel_nonexistent_raises_not_found(self):
        with pytest.raises(PurchaseOrderNotFoundError):
            PurchaseOrderService.cancel_order(99999)
