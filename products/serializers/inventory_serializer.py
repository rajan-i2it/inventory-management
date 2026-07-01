"""
Inventory serializers.

InventoryRecordSerializer — read (stock detail embedded in product responses)
LowStockItemSerializer    — read (low-stock alert list, includes product identifiers)
StockAdjustSerializer     — write input (stock adjustment endpoint)
"""

from rest_framework import serializers

from products.models.inventory import InventoryRecord


class InventoryRecordSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for InventoryRecord.

    Embedded inside ProductDetailSerializer and returned by the
    dedicated inventory endpoints.
    """

    class Meta:
        model = InventoryRecord
        fields = [
            "quantity_on_hand",
            "reorder_threshold",
            "reorder_quantity",
            "last_restocked_at",
            "updated_at",
        ]
        read_only_fields = fields


class LowStockItemSerializer(serializers.ModelSerializer):
    """
    Read serializer for the low-stock alert list.

    Extends the standard inventory fields with the product identifiers so
    the caller does not need a second request to know which product is low.
    """

    product_id = serializers.IntegerField(source="product.id", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)

    class Meta:
        model = InventoryRecord
        fields = [
            "product_id",
            "product_name",
            "product_sku",
            "quantity_on_hand",
            "reorder_threshold",
            "reorder_quantity",
            "last_restocked_at",
        ]
        read_only_fields = fields


class StockAdjustSerializer(serializers.Serializer):
    """
    Write input for POST /products/<pk>/inventory/adjust/.

    quantity_delta — positive to add stock, negative to reduce.
    reason         — human-readable note recorded in the audit log.
    """

    quantity_delta = serializers.IntegerField()
    reason = serializers.CharField(max_length=255)

    def validate_quantity_delta(self, value: int) -> int:
        """Reject a zero delta — it would be a no-op."""
        if value == 0:
            raise serializers.ValidationError("quantity_delta must not be zero.")
        return value
