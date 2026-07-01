"""
Purchase order service.

All write operations for PurchaseOrder and PurchaseOrderItem live here.
The critical receive_order path uses select_for_update() to prevent
concurrent requests from double-crediting inventory.
"""

import logging

from datetime import date

from django.db import transaction
from django.utils.timezone import now

from products.models.inventory import InventoryRecord
from suppliers.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from suppliers.selectors.purchase_order_selector import PurchaseOrderSelector
from suppliers.exceptions.supplier_exceptions import (
    PurchaseOrderNotFoundError,
    InvalidStatusTransitionError,
    OrderNotEditableError,
)
from common.constants.purchase_order_constants import PurchaseOrderStatus

logger = logging.getLogger("suppliers")


class PurchaseOrderService:
    """Business logic for purchase order lifecycle management."""

    # ------------------------------------------------------------------
    # CRUD operations
    # ------------------------------------------------------------------

    @staticmethod
    def create_order(data: dict) -> PurchaseOrder:
        """
        Create a new DRAFT purchase order with its line items.

        order_number is generated automatically; a unique DB constraint
        on the column acts as the final safety net against race conditions.

        Args:
            data: Validated data from PurchaseOrderCreateSerializer.
                  Must contain an 'items' list; all other keys map to
                  PurchaseOrder fields.

        Returns:
            The newly created PurchaseOrder with supplier and items pre-fetched.
        """
        items_data = data.pop("items")

        with transaction.atomic():
            order = PurchaseOrder.objects.create(
                order_number=PurchaseOrderService._generate_order_number(),
                **data,
            )
            PurchaseOrderItem.objects.bulk_create([
                PurchaseOrderItem(order=order, **item)
                for item in items_data
            ])

        logger.info(
            "Purchase order created | order=%s supplier=%s items=%s",
            order.order_number,
            order.supplier_id,
            len(items_data),
        )
        return PurchaseOrderSelector.get_order_by_id(order.pk)

    @staticmethod
    def update_order(order_id: int, data: dict) -> PurchaseOrder:
        """
        Update a DRAFT purchase order.

        Header fields (supplier, expected_delivery_date, notes) are updated
        individually. When 'items' is present the entire item list is replaced
        atomically — no partial item edits.

        Args:
            order_id: PK of the order to update.
            data:     Validated partial data from PurchaseOrderUpdateSerializer.

        Returns:
            The updated PurchaseOrder with fresh related data.

        Raises:
            PurchaseOrderNotFoundError: If no order with the given ID exists.
            OrderNotEditableError:      If the order is not in DRAFT status.
        """
        order = PurchaseOrderSelector.get_order_by_id(order_id)

        if order.status != PurchaseOrderStatus.DRAFT:
            raise OrderNotEditableError()

        items_data = data.pop("items", None)

        with transaction.atomic():
            if data:
                for field, value in data.items():
                    setattr(order, field, value)
                order.save(update_fields=list(data.keys()) + ["updated_at"])

            if items_data is not None:
                order.items.all().delete()
                PurchaseOrderItem.objects.bulk_create([
                    PurchaseOrderItem(order=order, **item)
                    for item in items_data
                ])

        return PurchaseOrderSelector.get_order_by_id(order_id)

    # ------------------------------------------------------------------
    # Status transition operations
    # ------------------------------------------------------------------

    @staticmethod
    def send_order(order_id: int) -> PurchaseOrder:
        """
        Transition a DRAFT order to SENT (i.e. dispatched to the supplier).

        Args:
            order_id: PK of the order to send.

        Returns:
            The updated PurchaseOrder.

        Raises:
            PurchaseOrderNotFoundError:  If no order with the given ID exists.
            InvalidStatusTransitionError: If the order is not in DRAFT status.
        """
        order = PurchaseOrderSelector.get_order_by_id(order_id)
        PurchaseOrderService._validate_transition(order, PurchaseOrderStatus.SENT)
        order.status = PurchaseOrderStatus.SENT
        order.save(update_fields=["status", "updated_at"])
        logger.info("Purchase order sent | order=%s", order.order_number)
        return order

    @staticmethod
    def receive_order(order_id: int) -> PurchaseOrder:
        """
        Mark a SENT order as RECEIVED and credit inventory for each line item.

        All inventory increments happen inside a single atomic transaction.
        select_for_update() is used on both the order row and the affected
        InventoryRecord rows to prevent concurrent receives from double-crediting
        stock (lost-update anomaly).

        Args:
            order_id: PK of the order to receive.

        Returns:
            The updated PurchaseOrder with fresh related data.

        Raises:
            PurchaseOrderNotFoundError:  If no order with the given ID exists.
            InvalidStatusTransitionError: If the order is not in SENT status.
        """
        with transaction.atomic():
            try:
                order = (
                    PurchaseOrder.objects
                    .select_for_update()
                    .prefetch_related("items")
                    .get(pk=order_id)
                )
            except PurchaseOrder.DoesNotExist:
                raise PurchaseOrderNotFoundError()

            PurchaseOrderService._validate_transition(order, PurchaseOrderStatus.RECEIVED)

            product_ids = [
                item.product_id
                for item in order.items.all()
                if item.product_id is not None
            ]

            inventory_map = {
                rec.product_id: rec
                for rec in InventoryRecord.objects
                .select_for_update()
                .filter(product_id__in=product_ids)
            }

            timestamp = now()
            items_to_update = []
            records_to_update = []

            for item in order.items.all():
                item.quantity_received = item.quantity_ordered
                items_to_update.append(item)

                if item.product_id in inventory_map:
                    record = inventory_map[item.product_id]
                    record.quantity_on_hand += item.quantity_ordered
                    record.last_restocked_at = timestamp
                    records_to_update.append(record)

            if records_to_update:
                InventoryRecord.objects.bulk_update(
                    records_to_update,
                    ["quantity_on_hand", "last_restocked_at", "updated_at"],
                )

            PurchaseOrderItem.objects.bulk_update(
                items_to_update,
                ["quantity_received", "updated_at"],
            )

            order.status = PurchaseOrderStatus.RECEIVED
            order.save(update_fields=["status", "updated_at"])

        logger.info(
            "Purchase order received | order=%s supplier=%s items=%s inventory_updated=%s",
            order.order_number,
            order.supplier_id,
            len(items_to_update),
            len(records_to_update),
        )
        return PurchaseOrderSelector.get_order_by_id(order_id)

    @staticmethod
    def cancel_order(order_id: int) -> PurchaseOrder:
        """
        Cancel a DRAFT or SENT purchase order.

        Args:
            order_id: PK of the order to cancel.

        Returns:
            The updated PurchaseOrder.

        Raises:
            PurchaseOrderNotFoundError:  If no order with the given ID exists.
            InvalidStatusTransitionError: If the order cannot be cancelled
                                          (already RECEIVED or CANCELLED).
        """
        order = PurchaseOrderSelector.get_order_by_id(order_id)
        PurchaseOrderService._validate_transition(order, PurchaseOrderStatus.CANCELLED)
        order.status = PurchaseOrderStatus.CANCELLED
        order.save(update_fields=["status", "updated_at"])
        logger.info("Purchase order cancelled | order=%s", order.order_number)
        return order

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_transition(order: PurchaseOrder, target_status: str) -> None:
        """
        Raise InvalidStatusTransitionError if moving to target_status is not
        permitted from the order's current status.
        """
        allowed = PurchaseOrderStatus.ALLOWED_TRANSITIONS.get(order.status, [])
        if target_status not in allowed:
            raise InvalidStatusTransitionError(
                f"Cannot transition order from '{order.status}' to '{target_status}'."
            )

    @staticmethod
    def _generate_order_number() -> str:
        """
        Generate a unique, human-readable order number in the format
        PO-YYYYMMDD-NNNN (e.g. PO-20260622-0001).

        Counts existing orders with the same date prefix and increments
        until an unused slot is found. The unique DB constraint on
        order_number is the final guard against any race condition.
        """
        date_str = date.today().strftime("%Y%m%d")
        prefix = f"PO-{date_str}-"
        count = PurchaseOrder.objects.filter(order_number__startswith=prefix).count() + 1
        candidate = f"{prefix}{count:04d}"
        while PurchaseOrder.objects.filter(order_number=candidate).exists():
            count += 1
            candidate = f"{prefix}{count:04d}"
        return candidate
