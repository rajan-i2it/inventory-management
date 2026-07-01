"""
Integration tests for the suppliers app.

Tests the full vertical slice: service → selector → database.
Each test verifies that the layers work correctly together and that
state is persisted and retrievable as expected end-to-end.
"""

import pytest
from decimal import Decimal

from suppliers.models.supplier import Supplier
from suppliers.models.contact import SupplierContact
from suppliers.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from suppliers.services.supplier_service import SupplierService
from suppliers.services.purchase_order_service import PurchaseOrderService
from suppliers.selectors.supplier_selector import SupplierSelector
from suppliers.selectors.purchase_order_selector import PurchaseOrderSelector
from suppliers.exceptions.supplier_exceptions import (
    InvalidStatusTransitionError,
    OrderNotEditableError,
)
from products.models.inventory import InventoryRecord
from products.selectors.inventory_selector import InventorySelector
from common.constants.purchase_order_constants import PurchaseOrderStatus


# ===========================================================================
# Supplier + contact creation workflow
# ===========================================================================

@pytest.mark.django_db
class TestSupplierContactWorkflow:
    """Create supplier → add contacts → verify DB state and primary logic."""

    def test_create_supplier_persists_to_database(self):
        SupplierService.create_supplier({"name": "Integration Corp"})
        assert Supplier.objects.filter(name="Integration Corp").exists()

    def test_supplier_is_retrievable_by_selector(self):
        supplier = SupplierService.create_supplier({"name": "Selector Test Co"})
        retrieved = SupplierSelector.get_supplier_by_id(supplier.pk)
        assert retrieved.name == "Selector Test Co"

    def test_new_supplier_has_no_contacts(self):
        supplier = SupplierService.create_supplier({"name": "Empty Vendor"})
        contacts = SupplierSelector.get_contacts_for_supplier(supplier.pk)
        assert contacts.count() == 0

    def test_add_primary_contact_is_persisted(self):
        supplier = SupplierService.create_supplier({"name": "Contact Vendor"})
        contact = SupplierService.add_contact(supplier.pk, {
            "first_name": "Alice",
            "last_name": "Primary",
            "is_primary": True,
        })
        assert SupplierContact.objects.filter(pk=contact.pk, is_primary=True).exists()

    def test_add_second_primary_demotes_first(self):
        supplier = SupplierService.create_supplier({"name": "Swap Vendor"})
        first = SupplierService.add_contact(supplier.pk, {
            "first_name": "First",
            "last_name": "One",
            "is_primary": True,
        })
        SupplierService.add_contact(supplier.pk, {
            "first_name": "Second",
            "last_name": "Two",
            "is_primary": True,
        })
        first.refresh_from_db()
        assert first.is_primary is False
        assert SupplierContact.objects.filter(supplier=supplier, is_primary=True).count() == 1

    def test_set_primary_contact_is_reflected_in_selector(self):
        supplier = SupplierService.create_supplier({"name": "Promote Vendor"})
        c1 = SupplierService.add_contact(supplier.pk, {
            "first_name": "A", "last_name": "One", "is_primary": True,
        })
        c2 = SupplierService.add_contact(supplier.pk, {
            "first_name": "B", "last_name": "Two", "is_primary": False,
        })
        SupplierService.set_primary_contact(c2.pk)
        contacts = SupplierSelector.get_contacts_for_supplier(supplier.pk)
        primary = contacts.filter(is_primary=True)
        assert primary.count() == 1
        assert primary.first().pk == c2.pk

    def test_deactivate_supplier_preserves_contacts(self):
        supplier = SupplierService.create_supplier({"name": "Inactive Vendor"})
        SupplierService.add_contact(supplier.pk, {
            "first_name": "John", "last_name": "Doe",
        })
        SupplierService.deactivate_supplier(supplier.pk)
        # Contacts are preserved after soft-delete.
        assert SupplierContact.objects.filter(supplier=supplier).count() == 1


# ===========================================================================
# Purchase order full lifecycle workflow
# ===========================================================================

@pytest.mark.django_db
class TestPurchaseOrderLifecycleWorkflow:
    """DRAFT → SENT → RECEIVED — verify status and inventory at each step."""

    def _create_order(self, supplier, product):
        return PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": [
                {"product_id": product.pk, "quantity_ordered": 30, "unit_cost": Decimal("50.00")}
            ],
        })

    def test_new_order_is_in_draft(self, supplier, product):
        order = self._create_order(supplier, product)
        assert order.status == PurchaseOrderStatus.DRAFT

    def test_order_is_retrievable_by_selector_after_create(self, supplier, product):
        order = self._create_order(supplier, product)
        retrieved = PurchaseOrderSelector.get_order_by_id(order.pk)
        assert retrieved.order_number == order.order_number

    def test_send_transitions_to_sent(self, supplier, product):
        order = self._create_order(supplier, product)
        sent = PurchaseOrderService.send_order(order.pk)
        assert sent.status == PurchaseOrderStatus.SENT

    def test_sent_order_cannot_be_edited(self, supplier, product):
        order = self._create_order(supplier, product)
        PurchaseOrderService.send_order(order.pk)
        with pytest.raises(OrderNotEditableError):
            PurchaseOrderService.update_order(order.pk, {"notes": "Too late."})

    def test_receive_transitions_to_received(self, supplier, product):
        order = self._create_order(supplier, product)
        PurchaseOrderService.send_order(order.pk)
        received = PurchaseOrderService.receive_order(order.pk)
        assert received.status == PurchaseOrderStatus.RECEIVED

    def test_receive_increments_inventory_correctly(self, supplier, product):
        order = self._create_order(supplier, product)
        initial_qty = InventoryRecord.objects.get(product=product).quantity_on_hand
        PurchaseOrderService.send_order(order.pk)
        PurchaseOrderService.receive_order(order.pk)
        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == initial_qty + 30

    def test_inventory_selector_reflects_updated_quantity(self, supplier, product):
        order = self._create_order(supplier, product)
        PurchaseOrderService.send_order(order.pk)
        PurchaseOrderService.receive_order(order.pk)
        record = InventorySelector.get_inventory_by_product(product.pk)
        assert record.quantity_on_hand == 30

    def test_received_order_cannot_be_cancelled(self, supplier, product):
        order = self._create_order(supplier, product)
        PurchaseOrderService.send_order(order.pk)
        PurchaseOrderService.receive_order(order.pk)
        with pytest.raises(InvalidStatusTransitionError):
            PurchaseOrderService.cancel_order(order.pk)

    def test_received_order_cannot_be_sent_again(self, supplier, product):
        order = self._create_order(supplier, product)
        PurchaseOrderService.send_order(order.pk)
        PurchaseOrderService.receive_order(order.pk)
        with pytest.raises(InvalidStatusTransitionError):
            PurchaseOrderService.send_order(order.pk)


# ===========================================================================
# Purchase order cancel workflow
# ===========================================================================

@pytest.mark.django_db
class TestPurchaseOrderCancelWorkflow:
    """Cancel from DRAFT and SENT — verify inventory is NOT modified."""

    def _create_order(self, supplier, product, qty=20):
        return PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": [{"product_id": product.pk, "quantity_ordered": qty, "unit_cost": Decimal("50.00")}],
        })

    def test_cancel_draft_order_sets_status(self, supplier, product):
        order = self._create_order(supplier, product)
        cancelled = PurchaseOrderService.cancel_order(order.pk)
        assert cancelled.status == PurchaseOrderStatus.CANCELLED

    def test_cancel_sent_order_sets_status(self, supplier, product):
        order = self._create_order(supplier, product)
        PurchaseOrderService.send_order(order.pk)
        cancelled = PurchaseOrderService.cancel_order(order.pk)
        assert cancelled.status == PurchaseOrderStatus.CANCELLED

    def test_cancel_does_not_alter_inventory(self, supplier, product):
        initial_qty = InventoryRecord.objects.get(product=product).quantity_on_hand
        order = self._create_order(supplier, product)
        PurchaseOrderService.send_order(order.pk)
        PurchaseOrderService.cancel_order(order.pk)
        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == initial_qty

    def test_cancelled_order_cannot_be_sent(self, supplier, product):
        order = self._create_order(supplier, product)
        PurchaseOrderService.cancel_order(order.pk)
        with pytest.raises(InvalidStatusTransitionError):
            PurchaseOrderService.send_order(order.pk)


# ===========================================================================
# Multi-item receive workflow
# ===========================================================================

@pytest.mark.django_db
class TestMultiItemReceiveWorkflow:
    """Order with multiple line items — each product's inventory is credited."""

    def test_all_products_inventory_incremented_on_receive(
        self, supplier, product, second_product
    ):
        order = PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": [
                {"product_id": product.pk, "quantity_ordered": 15, "unit_cost": Decimal("50.00")},
                {"product_id": second_product.pk, "quantity_ordered": 25, "unit_cost": Decimal("30.00")},
            ],
        })
        PurchaseOrderService.send_order(order.pk)
        PurchaseOrderService.receive_order(order.pk)

        record1 = InventoryRecord.objects.get(product=product)
        record2 = InventoryRecord.objects.get(product=second_product)
        assert record1.quantity_on_hand == 15
        assert record2.quantity_on_hand == 25

    def test_all_items_have_quantity_received_set(self, supplier, product, second_product):
        order = PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": [
                {"product_id": product.pk, "quantity_ordered": 10, "unit_cost": Decimal("50.00")},
                {"product_id": second_product.pk, "quantity_ordered": 20, "unit_cost": Decimal("30.00")},
            ],
        })
        PurchaseOrderService.send_order(order.pk)
        PurchaseOrderService.receive_order(order.pk)

        for item in order.items.all():
            item.refresh_from_db()
            assert item.quantity_received == item.quantity_ordered

    def test_cumulative_receives_from_multiple_orders(self, supplier, product):
        """Two separate orders received sequentially → inventory accumulates."""
        order1 = PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": [{"product_id": product.pk, "quantity_ordered": 10, "unit_cost": Decimal("50.00")}],
        })
        order2 = PurchaseOrderService.create_order({
            "supplier_id": supplier.pk,
            "items": [{"product_id": product.pk, "quantity_ordered": 20, "unit_cost": Decimal("50.00")}],
        })
        PurchaseOrderService.send_order(order1.pk)
        PurchaseOrderService.receive_order(order1.pk)
        PurchaseOrderService.send_order(order2.pk)
        PurchaseOrderService.receive_order(order2.pk)

        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == 30
