"""
Order item serializers.

OrderItemSerializer      — read (nested inside SalesOrderDetailSerializer)
OrderItemWriteSerializer — write input (nested inside SalesOrderCreateSerializer)
"""

from rest_framework import serializers

from sales.models.order_item import OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    """
    Read serializer for a single sales order line item.

    Exposes product identifiers alongside quantities and the computed subtotal
    so the caller has full line-level detail without a second request.
    subtotal is a model property (unit_price × quantity); exposed read-only.
    """

    product_id = serializers.IntegerField(source="product.id", read_only=True, default=None)
    product_name = serializers.CharField(source="product.name", read_only=True, default=None)
    product_sku = serializers.CharField(source="product.sku", read_only=True, default=None)
    subtotal = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product_id",
            "product_name",
            "product_sku",
            "quantity",
            "unit_price",
            "subtotal",
        ]
        read_only_fields = fields


class OrderItemWriteSerializer(serializers.Serializer):
    """
    Write input for a single line item nested inside SalesOrderCreateSerializer.

    unit_price is NOT accepted here — it is snapshotted from the product's
    current unit_price inside the service layer, ensuring the caller cannot
    manually override pricing.

    product_id is validated to confirm the product exists and is active.
    """

    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)

    def validate_product_id(self, value: int) -> int:
        from products.selectors.product_selector import ProductSelector
        from products.exceptions.product_exceptions import ProductNotFoundError

        try:
            product = ProductSelector.get_product_by_id(value)
        except ProductNotFoundError:
            raise serializers.ValidationError("Product not found.")
        if not product.is_active:
            raise serializers.ValidationError("Cannot add an archived product to an order.")
        return value
