"""
Integration tests for the sales app.

Tests the full vertical slice: service → selector → database.
Each test verifies that the layers work correctly together and that
state is persisted and retrievable as expected.

Key scenarios:
  1. Order creation workflow
  2. Full lifecycle (create → confirm → fulfil)
  3. Atomic inventory rollback on partial failure
  4. Price snapshot independence
  5. Cancellation workflow
"""

import pytest
from decimal import Decimal

from sales.services.order_service import SalesOrderService
from sales.selectors.order_selector import SalesOrderSelector
from sales.models.order import SalesOrder
from sales.models.order_item import OrderItem
from sales.exceptions.order_exceptions import (
    OrderNotFoundError,
    InvalidOrderStatusTransitionError,
)
from products.models.inventory import InventoryRecord
from products.selectors.inventory_selector import InventorySelector
from products.exceptions.product_exceptions import InsufficientStockError
from common.constants.order_constants import OrderStatus


# ===========================================================================
# Order creation workflow
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderCreationWorkflow:
    """create_order → verify DB state, selector retrieval, and item integrity."""

    def test_order_is_persisted_to_database(self, admin_user, product):
        data = {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)
        assert SalesOrder.objects.filter(pk=order.pk).exists()

    def test_items_are_persisted_to_database(self, admin_user, product, second_product):
        data = {
            "notes": "",
            "items": [
                {"product_id": product.pk, "quantity": 2},
                {"product_id": second_product.pk, "quantity": 1},
            ],
        }
        order = SalesOrderService.create_order(data, admin_user)
        assert OrderItem.objects.filter(order=order).count() == 2

    def test_total_amount_is_computed_and_stored(self, admin_user, product):
        # product.unit_price = $100, qty = 4 → $400
        data = {"notes": "", "items": [{"product_id": product.pk, "quantity": 4}]}
        order = SalesOrderService.create_order(data, admin_user)
        db_order = SalesOrder.objects.get(pk=order.pk)
        assert db_order.total_amount == Decimal("400.00")

    def test_multi_item_total_amount_is_correct(
        self, admin_user, product, second_product
    ):
        # product: $100 × 2 = $200; second_product: $50 × 3 = $150 → $350
        data = {
            "notes": "",
            "items": [
                {"product_id": product.pk, "quantity": 2},
                {"product_id": second_product.pk, "quantity": 3},
            ],
        }
        order = SalesOrderService.create_order(data, admin_user)
        assert order.total_amount == Decimal("350.00")

    def test_created_order_is_retrievable_by_selector(self, admin_user, product):
        data = {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)
        retrieved = SalesOrderSelector.get_order_by_id(order.pk)
        assert retrieved.pk == order.pk

    def test_selector_prefetches_items_and_products(self, admin_user, product):
        data = {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)
        retrieved = SalesOrderSelector.get_order_by_id(order.pk)
        # Accessing items and their products must not trigger extra queries
        # (they are prefetched). This assertion verifies no RelatedObjectDoesNotExist.
        item = retrieved.items.all()[0]
        assert item.product.pk == product.pk

    def test_price_snapshot_is_independent_of_later_price_change(
        self, admin_user, product
    ):
        original_price = product.unit_price  # $100.00
        data = {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)

        # Change the product price after order creation
        product.unit_price = Decimal("999.99")
        product.save(update_fields=["unit_price", "updated_at"])

        # The order item must still carry the original snapshot price
        item = OrderItem.objects.get(order=order)
        assert item.unit_price == original_price

    def test_creation_does_not_affect_inventory(self, admin_user, product_with_stock):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 50}]}
        SalesOrderService.create_order(data, admin_user)
        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 100  # untouched


# ===========================================================================
# Full lifecycle workflow (create → confirm → fulfil)
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderFulfilmentWorkflow:
    """Tests the complete order lifecycle ending at FULFILLED."""

    def test_full_lifecycle_changes_status_correctly(
        self, admin_user, product_with_stock
    ):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 10}]}
        order = SalesOrderService.create_order(data, admin_user)
        assert order.status == OrderStatus.DRAFT

        order = SalesOrderService.confirm_order(order.pk)
        assert order.status == OrderStatus.CONFIRMED

        order = SalesOrderService.fulfil_order(order.pk)
        assert order.status == OrderStatus.FULFILLED

    def test_fulfil_decrements_inventory_correctly(
        self, admin_user, product_with_stock
    ):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 30}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)
        SalesOrderService.fulfil_order(order.pk)

        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 70  # 100 - 30

    def test_fulfil_decrements_all_items_in_multi_item_order(
        self, admin_user, product_with_stock, second_product
    ):
        # product_with_stock: 100 units; second_product: 50 units
        data = {
            "notes": "",
            "items": [
                {"product_id": product_with_stock.pk, "quantity": 20},
                {"product_id": second_product.pk, "quantity": 15},
            ],
        }
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)
        SalesOrderService.fulfil_order(order.pk)

        record1 = InventoryRecord.objects.get(product=product_with_stock)
        record2 = InventoryRecord.objects.get(product=second_product)
        assert record1.quantity_on_hand == 80   # 100 - 20
        assert record2.quantity_on_hand == 35   # 50 - 15

    def test_fulfilled_order_status_persisted_to_database(
        self, admin_user, product_with_stock
    ):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)
        SalesOrderService.fulfil_order(order.pk)

        db_order = SalesOrder.objects.get(pk=order.pk)
        assert db_order.status == OrderStatus.FULFILLED
        assert db_order.fulfilled_at is not None

    def test_fulfilled_order_is_retrievable_by_selector(
        self, admin_user, product_with_stock
    ):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 5}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)
        SalesOrderService.fulfil_order(order.pk)

        retrieved = SalesOrderSelector.get_order_by_id(order.pk)
        assert retrieved.status == OrderStatus.FULFILLED

    def test_selector_get_orders_by_status_returns_fulfilled(
        self, admin_user, product_with_stock, draft_order
    ):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 2}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)
        SalesOrderService.fulfil_order(order.pk)

        fulfilled_pks = [
            o.pk for o in SalesOrderSelector.get_orders_by_status(OrderStatus.FULFILLED)
        ]
        assert order.pk in fulfilled_pks
        assert draft_order.pk not in fulfilled_pks


# ===========================================================================
# Atomic inventory rollback on partial failure
# ===========================================================================

@pytest.mark.django_db
class TestAtomicInventoryRollback:
    """
    fulfil_order must decrement ALL items or NONE.

    If one item has insufficient stock, the entire transaction must be
    rolled back — no partial inventory deductions.
    """

    def test_insufficient_stock_on_first_item_raises_error(
        self, admin_user, product_no_stock
    ):
        data = {"notes": "", "items": [{"product_id": product_no_stock.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)

        with pytest.raises(InsufficientStockError):
            SalesOrderService.fulfil_order(order.pk)

    def test_partial_failure_leaves_all_inventory_unchanged(
        self, admin_user, product_with_stock, product_no_stock
    ):
        # product_with_stock: 100 units (would succeed)
        # product_no_stock:     0 units (will fail)
        data = {
            "notes": "",
            "items": [
                {"product_id": product_with_stock.pk, "quantity": 10},  # would pass
                {"product_id": product_no_stock.pk, "quantity": 1},     # will fail
            ],
        }
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)

        with pytest.raises(InsufficientStockError):
            SalesOrderService.fulfil_order(order.pk)

        # product_with_stock inventory must be untouched — transaction rolled back
        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 100

    def test_partial_failure_leaves_order_in_confirmed_status(
        self, admin_user, product_with_stock, product_no_stock
    ):
        data = {
            "notes": "",
            "items": [
                {"product_id": product_with_stock.pk, "quantity": 5},
                {"product_id": product_no_stock.pk, "quantity": 1},
            ],
        }
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)

        with pytest.raises(InsufficientStockError):
            SalesOrderService.fulfil_order(order.pk)

        order_in_db = SalesOrder.objects.get(pk=order.pk)
        assert order_in_db.status == OrderStatus.CONFIRMED  # not changed

    def test_fulfil_at_exact_stock_boundary_succeeds(
        self, admin_user, product_with_stock
    ):
        # product_with_stock has exactly 100 units; order wants exactly 100
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 100}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)
        SalesOrderService.fulfil_order(order.pk)

        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 0

    def test_fulfil_one_unit_over_stock_raises_error(
        self, admin_user, product_with_stock
    ):
        # Request 101 when only 100 are available
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 101}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)

        with pytest.raises(InsufficientStockError):
            SalesOrderService.fulfil_order(order.pk)


# ===========================================================================
# Cancellation workflow
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderCancellationWorkflow:
    """Cancellation at DRAFT and CONFIRMED never touches inventory."""

    def test_cancel_draft_order_persists_cancelled_status(
        self, admin_user, product
    ):
        data = {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.cancel_order(order.pk)

        db_order = SalesOrder.objects.get(pk=order.pk)
        assert db_order.status == OrderStatus.CANCELLED
        assert db_order.cancelled_at is not None

    def test_cancel_confirmed_order_persists_cancelled_status(
        self, admin_user, product_with_stock
    ):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 5}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)
        SalesOrderService.cancel_order(order.pk)

        db_order = SalesOrder.objects.get(pk=order.pk)
        assert db_order.status == OrderStatus.CANCELLED

    def test_cancel_draft_does_not_change_inventory(self, admin_user, product_with_stock):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 10}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.cancel_order(order.pk)

        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 100  # untouched

    def test_cancel_confirmed_does_not_change_inventory(
        self, admin_user, product_with_stock
    ):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 10}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)
        SalesOrderService.cancel_order(order.pk)

        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 100  # untouched — inventory only moves at FULFIL

    def test_cancelled_order_cannot_be_confirmed(self, admin_user, product):
        data = {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.cancel_order(order.pk)

        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.confirm_order(order.pk)

    def test_cancelled_order_cannot_be_fulfilled(self, admin_user, product):
        data = {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.cancel_order(order.pk)

        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.fulfil_order(order.pk)

    def test_fulfilled_order_cannot_be_cancelled(
        self, admin_user, product_with_stock
    ):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)
        SalesOrderService.confirm_order(order.pk)
        SalesOrderService.fulfil_order(order.pk)

        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.cancel_order(order.pk)


# ===========================================================================
# Selector workflow
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderSelectorWorkflow:
    """Selectors return correct data after service-layer operations."""

    def test_get_all_orders_returns_all_created_orders(
        self, admin_user, product, second_product
    ):
        SalesOrderService.create_order(
            {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}, admin_user
        )
        SalesOrderService.create_order(
            {"notes": "", "items": [{"product_id": second_product.pk, "quantity": 1}]}, admin_user
        )
        orders = list(SalesOrderSelector.get_all_orders())
        assert len(orders) >= 2

    def test_get_orders_by_user_returns_only_that_user_orders(
        self, admin_user, manager_user, product
    ):
        SalesOrderService.create_order(
            {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}, admin_user
        )
        orders = list(SalesOrderSelector.get_orders_by_user(admin_user.pk))
        for o in orders:
            assert o.created_by_id == admin_user.pk

    def test_get_order_by_number_returns_correct_order(self, admin_user, product):
        data = {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}
        order = SalesOrderService.create_order(data, admin_user)
        retrieved = SalesOrderSelector.get_order_by_number(order.order_number)
        assert retrieved.pk == order.pk

    def test_get_order_by_nonexistent_id_raises_not_found(self):
        with pytest.raises(OrderNotFoundError):
            SalesOrderSelector.get_order_by_id(99999)
