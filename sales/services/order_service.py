"""
Sales order service.

All business logic for the sales order lifecycle lives here.
This service orchestrates cross-domain operations (sales + inventory)
within atomic database transactions.
"""

import logging

from datetime import date
from decimal import Decimal

from django.db import transaction
from django.utils.timezone import now

from products.models.inventory import InventoryRecord
from products.models.product import Product
from products.exceptions.product_exceptions import InsufficientStockError
from sales.models.order import SalesOrder
from sales.models.order_item import OrderItem
from sales.selectors.order_selector import SalesOrderSelector
from sales.exceptions.order_exceptions import (
    OrderNotFoundError,
    InvalidOrderStatusTransitionError,
)
from common.constants.order_constants import OrderStatus

logger = logging.getLogger("sales")


class SalesOrderService:
    """Business logic for sales order lifecycle management."""

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    @staticmethod
    def create_order(data: dict, created_by) -> SalesOrder:
        """
        Create a new sales order in DRAFT status with its line items.

        unit_price is snapshotted from each product's current unit_price
        at creation time so historical orders remain accurate if prices
        change later. total_amount is computed from the line items and
        stored immediately on the order.

        Args:
            data:       Validated data from SalesOrderCreateSerializer.
                        Must contain an 'items' list; all other keys map
                        to SalesOrder fields.
            created_by: The User creating the order.

        Returns:
            The newly created SalesOrder with created_by and items pre-fetched.
        """
        items_data = data.pop("items")

        product_ids = [item["product_id"] for item in items_data]
        product_map: dict[int, Product] = {
            p.id: p
            for p in Product.objects.filter(id__in=product_ids)
        }

        with transaction.atomic():
            order = SalesOrder.objects.create(
                order_number=SalesOrderService._generate_order_number(),
                created_by=created_by,
                **data,
            )

            order_items = []
            total = Decimal("0.00")
            for item in items_data:
                product = product_map[item["product_id"]]
                unit_price = product.unit_price
                qty = item["quantity"]
                order_items.append(
                    OrderItem(
                        order=order,
                        product=product,
                        quantity=qty,
                        unit_price=unit_price,
                    )
                )
                total += unit_price * qty

            OrderItem.objects.bulk_create(order_items)
            order.total_amount = total
            order.save(update_fields=["total_amount", "updated_at"])

        logger.info(
            "Sales order created | order=%s user=%s items=%s total=%s",
            order.order_number,
            created_by.id if created_by else None,
            len(items_data),
            total,
        )
        return SalesOrderSelector.get_order_by_id(order.pk)

    # ------------------------------------------------------------------
    # Status transitions
    # ------------------------------------------------------------------

    @staticmethod
    def confirm_order(order_id: int) -> SalesOrder:
        """
        Transition order from DRAFT → CONFIRMED.

        Recalculates and snapshots total_amount from current line items
        at confirm time. Sets confirmed_at to the current UTC timestamp.

        Args:
            order_id: PK of the order to confirm.

        Returns:
            The updated SalesOrder with fresh related data.

        Raises:
            OrderNotFoundError:                If no order with the given ID exists.
            InvalidOrderStatusTransitionError: If the order is not in DRAFT status.
        """
        order = SalesOrderSelector.get_order_by_id(order_id)
        SalesOrderService._validate_transition(order, OrderStatus.CONFIRMED)

        total = sum(
            (item.unit_price * item.quantity for item in order.items.all()),
            Decimal("0.00"),
        )
        order.status = OrderStatus.CONFIRMED
        order.confirmed_at = now()
        order.total_amount = total
        order.save(update_fields=["status", "confirmed_at", "total_amount", "updated_at"])

        logger.info(
            "Sales order confirmed | order=%s total=%s",
            order.order_number,
            total,
        )
        return SalesOrderSelector.get_order_by_id(order_id)

    @staticmethod
    def fulfil_order(order_id: int) -> SalesOrder:
        """
        Transition order from CONFIRMED → FULFILLED and decrement inventory.

        All inventory decrements happen inside a single atomic transaction.
        select_for_update() is used on both the SalesOrder row and every
        affected InventoryRecord row to prevent concurrent fulfil operations
        from producing an incorrect final stock count (lost-update anomaly).

        A full pre-check pass validates all stock levels before any write
        so the transaction fails atomically — no partial inventory deductions.

        Args:
            order_id: PK of the order to fulfil.

        Returns:
            The updated SalesOrder with fresh related data.

        Raises:
            OrderNotFoundError:                If no order with the given ID exists.
            InvalidOrderStatusTransitionError: If the order is not in CONFIRMED status.
            InsufficientStockError:            If any product has insufficient stock.
        """
        with transaction.atomic():
            try:
                order = (
                    SalesOrder.objects
                    .select_for_update()
                    .prefetch_related("items__product")
                    .get(pk=order_id)
                )
            except SalesOrder.DoesNotExist:
                raise OrderNotFoundError()

            SalesOrderService._validate_transition(order, OrderStatus.FULFILLED)

            product_ids = [
                item.product_id
                for item in order.items.all()
                if item.product_id is not None
            ]

            inventory_map: dict[int, InventoryRecord] = {
                rec.product_id: rec
                for rec in InventoryRecord.objects
                .select_for_update()
                .filter(product_id__in=product_ids)
            }

            # Pre-check: validate every line before writing anything so
            # the entire transaction fails atomically on first shortage.
            for item in order.items.all():
                if item.product_id is None:
                    continue
                record = inventory_map.get(item.product_id)
                available = record.quantity_on_hand if record else 0
                if available < item.quantity:
                    product_name = item.product.name if item.product else f"id={item.product_id}"
                    raise InsufficientStockError(
                        f"Insufficient stock for '{product_name}'. "
                        f"Available: {available}, Required: {item.quantity}."
                    )

            # All checks passed — apply inventory deductions in bulk.
            records_to_update = []
            for item in order.items.all():
                if item.product_id is None:
                    continue
                record = inventory_map[item.product_id]
                record.quantity_on_hand -= item.quantity
                records_to_update.append(record)

            if records_to_update:
                InventoryRecord.objects.bulk_update(
                    records_to_update,
                    ["quantity_on_hand", "updated_at"],
                )

            order.status = OrderStatus.FULFILLED
            order.fulfilled_at = now()
            order.save(update_fields=["status", "fulfilled_at", "updated_at"])

        logger.info(
            "Sales order fulfilled | order=%s items=%s inventory_updated=%s",
            order.order_number,
            len(product_ids),
            len(records_to_update),
        )
        return SalesOrderSelector.get_order_by_id(order_id)

    @staticmethod
    def cancel_order(order_id: int) -> SalesOrder:
        """
        Cancel an order in DRAFT or CONFIRMED status.

        Inventory is only decremented at fulfilment, so cancellation never
        needs to restore stock — even for CONFIRMED orders.
        Sets cancelled_at to the current UTC timestamp.

        Args:
            order_id: PK of the order to cancel.

        Returns:
            The updated SalesOrder.

        Raises:
            OrderNotFoundError:                If no order with the given ID exists.
            InvalidOrderStatusTransitionError: If the order is FULFILLED or already
                                               CANCELLED.
        """
        order = SalesOrderSelector.get_order_by_id(order_id)
        SalesOrderService._validate_transition(order, OrderStatus.CANCELLED)

        order.status = OrderStatus.CANCELLED
        order.cancelled_at = now()
        order.save(update_fields=["status", "cancelled_at", "updated_at"])

        logger.info("Sales order cancelled | order=%s", order.order_number)
        return order

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_transition(order: SalesOrder, target_status: str) -> None:
        """
        Raise InvalidOrderStatusTransitionError if moving to target_status
        is not permitted from the order's current status.
        """
        allowed = OrderStatus.ALLOWED_TRANSITIONS.get(order.status, [])
        if target_status not in allowed:
            raise InvalidOrderStatusTransitionError(
                f"Cannot transition order from '{order.status}' to '{target_status}'."
            )

    @staticmethod
    def _generate_order_number() -> str:
        """
        Generate a unique, human-readable order number in the format
        ORD-YYYYMMDD-NNNN (e.g. ORD-20260623-0001).

        Counts existing orders with the same date prefix and increments
        until an unused slot is found. The unique DB constraint on
        order_number is the final guard against any race condition.
        """
        date_str = date.today().strftime("%Y%m%d")
        prefix = f"ORD-{date_str}-"
        count = SalesOrder.objects.filter(order_number__startswith=prefix).count() + 1
        candidate = f"{prefix}{count:04d}"
        while SalesOrder.objects.filter(order_number=candidate).exists():
            count += 1
            candidate = f"{prefix}{count:04d}"
        return candidate
