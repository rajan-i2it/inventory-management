"""
Unit tests for SalesOrderService.

Each test exercises one service method in isolation against the
in-memory SQLite test database (configured in testing.py).
Fixtures are provided by sales/tests/conftest.py.
"""

import re
import pytest
from decimal import Decimal
from django.utils.timezone import now

from sales.services.order_service import SalesOrderService
from sales.models.order import SalesOrder
from sales.models.order_item import OrderItem
from sales.exceptions.order_exceptions import (
    OrderNotFoundError,
    InvalidOrderStatusTransitionError,
)
from products.models.inventory import InventoryRecord
from products.exceptions.product_exceptions import InsufficientStockError
from common.constants.order_constants import OrderStatus


# ===========================================================================
# SalesOrderService.create_order
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderServiceCreate:
    """Tests for SalesOrderService.create_order()."""

    def _data(self, product, qty=1):
        return {"notes": "unit test", "items": [{"product_id": product.pk, "quantity": qty}]}

    def test_create_returns_sales_order_instance(self, admin_user, product):
        order = SalesOrderService.create_order(self._data(product), admin_user)
        assert isinstance(order, SalesOrder)
        assert order.pk is not None

    def test_create_status_is_draft(self, admin_user, product):
        order = SalesOrderService.create_order(self._data(product), admin_user)
        assert order.status == OrderStatus.DRAFT

    def test_create_assigns_created_by(self, admin_user, product):
        order = SalesOrderService.create_order(self._data(product), admin_user)
        assert order.created_by_id == admin_user.pk

    def test_create_order_number_follows_format(self, admin_user, product):
        order = SalesOrderService.create_order(self._data(product), admin_user)
        assert re.match(r"^ORD-\d{8}-\d{4}$", order.order_number)

    def test_create_persists_order_to_database(self, admin_user, product):
        order = SalesOrderService.create_order(self._data(product), admin_user)
        assert SalesOrder.objects.filter(pk=order.pk).exists()

    def test_create_persists_items_to_database(self, admin_user, product):
        order = SalesOrderService.create_order(self._data(product, qty=3), admin_user)
        assert order.items.count() == 1

    def test_create_snapshots_unit_price_from_product(self, admin_user, product):
        order = SalesOrderService.create_order(self._data(product), admin_user)
        item = order.items.first()
        assert item.unit_price == product.unit_price

    def test_create_computes_total_amount(self, admin_user, product):
        # product.unit_price = $100.00, qty = 3 → total = $300.00
        order = SalesOrderService.create_order(self._data(product, qty=3), admin_user)
        assert order.total_amount == Decimal("300.00")

    def test_create_multi_item_computes_correct_total(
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

    def test_create_multi_item_persists_correct_item_count(
        self, admin_user, product, second_product
    ):
        data = {
            "notes": "",
            "items": [
                {"product_id": product.pk, "quantity": 1},
                {"product_id": second_product.pk, "quantity": 1},
            ],
        }
        order = SalesOrderService.create_order(data, admin_user)
        assert order.items.count() == 2

    def test_create_does_not_affect_inventory(self, admin_user, product_with_stock):
        data = {"notes": "", "items": [{"product_id": product_with_stock.pk, "quantity": 10}]}
        SalesOrderService.create_order(data, admin_user)
        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 100  # unchanged

    def test_two_orders_on_same_day_get_different_numbers(
        self, admin_user, product, second_product
    ):
        data1 = {"notes": "", "items": [{"product_id": product.pk, "quantity": 1}]}
        data2 = {"notes": "", "items": [{"product_id": second_product.pk, "quantity": 1}]}
        o1 = SalesOrderService.create_order(data1, admin_user)
        o2 = SalesOrderService.create_order(data2, admin_user)
        assert o1.order_number != o2.order_number


# ===========================================================================
# SalesOrderService.confirm_order
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderServiceConfirm:
    """Tests for SalesOrderService.confirm_order()."""

    def test_confirm_changes_status_to_confirmed(self, draft_order):
        order = SalesOrderService.confirm_order(draft_order.pk)
        assert order.status == OrderStatus.CONFIRMED

    def test_confirm_persists_status_to_database(self, draft_order):
        SalesOrderService.confirm_order(draft_order.pk)
        draft_order.refresh_from_db()
        assert draft_order.status == OrderStatus.CONFIRMED

    def test_confirm_sets_confirmed_at_timestamp(self, draft_order):
        order = SalesOrderService.confirm_order(draft_order.pk)
        assert order.confirmed_at is not None

    def test_confirm_computes_and_snapshots_total_amount(self, draft_order):
        # draft_order: 2 × $100 = $200
        order = SalesOrderService.confirm_order(draft_order.pk)
        assert order.total_amount == Decimal("200.00")

    def test_confirm_returns_updated_order_with_items(self, draft_order):
        order = SalesOrderService.confirm_order(draft_order.pk)
        assert order.items.count() == 1

    def test_confirm_already_confirmed_raises_invalid_transition(self, confirmed_order):
        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.confirm_order(confirmed_order.pk)

    def test_confirm_fulfilled_order_raises_invalid_transition(self, fulfilled_order):
        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.confirm_order(fulfilled_order.pk)

    def test_confirm_cancelled_order_raises_invalid_transition(self, cancelled_order):
        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.confirm_order(cancelled_order.pk)

    def test_confirm_nonexistent_order_raises_not_found(self):
        with pytest.raises(OrderNotFoundError):
            SalesOrderService.confirm_order(99999)


# ===========================================================================
# SalesOrderService.fulfil_order
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderServiceFulfil:
    """Tests for SalesOrderService.fulfil_order()."""

    def test_fulfil_changes_status_to_fulfilled(self, confirmed_order):
        order = SalesOrderService.fulfil_order(confirmed_order.pk)
        assert order.status == OrderStatus.FULFILLED

    def test_fulfil_persists_status_to_database(self, confirmed_order):
        SalesOrderService.fulfil_order(confirmed_order.pk)
        confirmed_order.refresh_from_db()
        assert confirmed_order.status == OrderStatus.FULFILLED

    def test_fulfil_sets_fulfilled_at_timestamp(self, confirmed_order):
        order = SalesOrderService.fulfil_order(confirmed_order.pk)
        assert order.fulfilled_at is not None

    def test_fulfil_decrements_inventory_by_ordered_quantity(
        self, confirmed_order, product_with_stock
    ):
        # confirmed_order has qty=5, product_with_stock has 100 → expect 95
        SalesOrderService.fulfil_order(confirmed_order.pk)
        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 95

    def test_fulfil_insufficient_stock_raises_error(self, admin_user, product):
        # product has 0 stock
        order = SalesOrder.objects.create(
            order_number="ORD-UNIT-INS-001",
            created_by=admin_user,
            status=OrderStatus.CONFIRMED,
            total_amount=Decimal("100.00"),
            confirmed_at=now(),
        )
        OrderItem.objects.create(
            order=order, product=product, quantity=1, unit_price=product.unit_price
        )
        with pytest.raises(InsufficientStockError):
            SalesOrderService.fulfil_order(order.pk)

    def test_fulfil_insufficient_stock_leaves_inventory_unchanged(
        self, admin_user, product_with_stock
    ):
        # Request more than available (100 units, request 200)
        order = SalesOrder.objects.create(
            order_number="ORD-UNIT-INS-002",
            created_by=admin_user,
            status=OrderStatus.CONFIRMED,
            total_amount=Decimal("20000.00"),
            confirmed_at=now(),
        )
        OrderItem.objects.create(
            order=order,
            product=product_with_stock,
            quantity=200,
            unit_price=product_with_stock.unit_price,
        )
        with pytest.raises(InsufficientStockError):
            SalesOrderService.fulfil_order(order.pk)
        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 100  # transaction rolled back

    def test_fulfil_draft_order_raises_invalid_transition(self, draft_order):
        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.fulfil_order(draft_order.pk)

    def test_fulfil_cancelled_order_raises_invalid_transition(self, cancelled_order):
        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.fulfil_order(cancelled_order.pk)

    def test_fulfil_already_fulfilled_raises_invalid_transition(self, fulfilled_order):
        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.fulfil_order(fulfilled_order.pk)

    def test_fulfil_nonexistent_order_raises_not_found(self):
        with pytest.raises(OrderNotFoundError):
            SalesOrderService.fulfil_order(99999)


# ===========================================================================
# SalesOrderService.cancel_order
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderServiceCancel:
    """Tests for SalesOrderService.cancel_order()."""

    def test_cancel_draft_order_changes_status(self, draft_order):
        order = SalesOrderService.cancel_order(draft_order.pk)
        assert order.status == OrderStatus.CANCELLED

    def test_cancel_confirmed_order_changes_status(self, confirmed_order):
        order = SalesOrderService.cancel_order(confirmed_order.pk)
        assert order.status == OrderStatus.CANCELLED

    def test_cancel_persists_status_to_database(self, draft_order):
        SalesOrderService.cancel_order(draft_order.pk)
        draft_order.refresh_from_db()
        assert draft_order.status == OrderStatus.CANCELLED

    def test_cancel_sets_cancelled_at_timestamp(self, draft_order):
        order = SalesOrderService.cancel_order(draft_order.pk)
        assert order.cancelled_at is not None

    def test_cancel_draft_order_does_not_change_inventory(self, draft_order, product):
        SalesOrderService.cancel_order(draft_order.pk)
        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == 0  # never touched

    def test_cancel_confirmed_order_does_not_change_inventory(
        self, confirmed_order, product_with_stock
    ):
        SalesOrderService.cancel_order(confirmed_order.pk)
        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 100  # unchanged

    def test_cancel_fulfilled_order_raises_invalid_transition(self, fulfilled_order):
        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.cancel_order(fulfilled_order.pk)

    def test_cancel_already_cancelled_raises_invalid_transition(self, cancelled_order):
        with pytest.raises(InvalidOrderStatusTransitionError):
            SalesOrderService.cancel_order(cancelled_order.pk)

    def test_cancel_nonexistent_order_raises_not_found(self):
        with pytest.raises(OrderNotFoundError):
            SalesOrderService.cancel_order(99999)


# ===========================================================================
# SalesOrderService._generate_order_number
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderServiceGenerateOrderNumber:
    """Tests for SalesOrderService._generate_order_number()."""

    def test_returns_correct_format(self):
        number = SalesOrderService._generate_order_number()
        assert re.match(r"^ORD-\d{8}-\d{4}$", number)

    def test_starts_with_ord_prefix(self):
        number = SalesOrderService._generate_order_number()
        assert number.startswith("ORD-")

    def test_generates_unique_number_on_collision(self):
        first = SalesOrderService._generate_order_number()
        SalesOrder.objects.create(
            order_number=first,
            status=OrderStatus.DRAFT,
            total_amount=Decimal("0.00"),
        )
        second = SalesOrderService._generate_order_number()
        assert first != second

    def test_second_number_counter_is_incremented(self):
        first = SalesOrderService._generate_order_number()
        SalesOrder.objects.create(
            order_number=first,
            status=OrderStatus.DRAFT,
            total_amount=Decimal("0.00"),
        )
        second = SalesOrderService._generate_order_number()
        # Both share the same date prefix; suffix of second must be > first
        first_seq = int(first.split("-")[-1])
        second_seq = int(second.split("-")[-1])
        assert second_seq > first_seq
