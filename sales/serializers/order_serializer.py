"""
Sales order serializers.

SalesOrderListSerializer   — compact read (list endpoint)
SalesOrderDetailSerializer — full read with nested items (retrieve endpoint)
SalesOrderCreateSerializer — write input for order creation
"""

from rest_framework import serializers

from sales.models.order import SalesOrder
from sales.serializers.order_item_serializer import OrderItemSerializer, OrderItemWriteSerializer


# ---------------------------------------------------------------------------
# Read serializers
# ---------------------------------------------------------------------------

class SalesOrderListSerializer(serializers.ModelSerializer):
    """
    Compact sales order representation for list responses.

    Shows the key fields needed for a summary table view without the
    overhead of nested items.
    """

    created_by_email = serializers.EmailField(
        source="created_by.email",
        read_only=True,
        default=None,
    )

    class Meta:
        model = SalesOrder
        fields = [
            "id",
            "order_number",
            "status",
            "total_amount",
            "created_by_email",
            "created_at",
        ]


class SalesOrderDetailSerializer(serializers.ModelSerializer):
    """
    Full sales order representation for retrieve responses.

    Includes nested line items with product details and all lifecycle
    timestamps so the caller has complete order state in one response.
    """

    created_by_email = serializers.EmailField(
        source="created_by.email",
        read_only=True,
        default=None,
    )
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = SalesOrder
        fields = [
            "id",
            "order_number",
            "status",
            "notes",
            "total_amount",
            "created_by_email",
            "items",
            "confirmed_at",
            "fulfilled_at",
            "cancelled_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


# ---------------------------------------------------------------------------
# Write serializer
# ---------------------------------------------------------------------------

class SalesOrderCreateSerializer(serializers.Serializer):
    """
    Input for POST /sales/orders/.

    notes is optional. At least one item is required. Duplicate products
    within the same order are rejected at validation time.

    unit_price is NOT accepted — it is snapshotted from the product's
    current price inside the service layer.
    """

    notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = OrderItemWriteSerializer(many=True)

    def validate_items(self, value: list) -> list:
        if not value:
            raise serializers.ValidationError("At least one item is required.")
        product_ids = [item["product_id"] for item in value]
        if len(product_ids) != len(set(product_ids)):
            raise serializers.ValidationError(
                "Duplicate products are not allowed in a single order."
            )
        return value
