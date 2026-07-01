"""
Purchase order serializers.

PurchaseOrderItemSerializer      — read (nested inside detail/create responses)
PurchaseOrderItemWriteSerializer — write input (nested inside order create/update)
PurchaseOrderListSerializer      — compact read (list endpoint)
PurchaseOrderDetailSerializer    — full read with nested items (retrieve endpoint)
PurchaseOrderCreateSerializer    — write input for order creation
PurchaseOrderUpdateSerializer    — write input for partial order updates (DRAFT only)
"""

from rest_framework import serializers

from suppliers.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from common.constants.purchase_order_constants import PurchaseOrderStatus


# ---------------------------------------------------------------------------
# Item serializers
# ---------------------------------------------------------------------------

class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    """
    Read serializer for a single purchase order line item.

    Exposes product identifiers alongside quantities so the caller does
    not need a second request to know which product a line refers to.
    line_total is a computed model property; exposed as a read-only field.
    """

    product_id = serializers.IntegerField(source="product.id", read_only=True, default=None)
    product_name = serializers.CharField(source="product.name", read_only=True, default=None)
    product_sku = serializers.CharField(source="product.sku", read_only=True, default=None)
    line_total = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )

    class Meta:
        model = PurchaseOrderItem
        fields = [
            "id",
            "product_id",
            "product_name",
            "product_sku",
            "quantity_ordered",
            "quantity_received",
            "unit_cost",
            "line_total",
        ]
        read_only_fields = fields


class PurchaseOrderItemWriteSerializer(serializers.Serializer):
    """
    Write input for a single line item nested inside order create / update.

    product_id is validated to ensure the product exists and is active.
    """

    product_id = serializers.IntegerField()
    quantity_ordered = serializers.IntegerField(min_value=1)
    unit_cost = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)

    def validate_product_id(self, value: int) -> int:
        from products.selectors.product_selector import ProductSelector
        from products.exceptions.product_exceptions import ProductNotFoundError
        try:
            product = ProductSelector.get_product_by_id(value)
        except ProductNotFoundError:
            raise serializers.ValidationError("Product not found.")
        if not product.is_active:
            raise serializers.ValidationError("Cannot order an archived product.")
        return value


# ---------------------------------------------------------------------------
# Order read serializers
# ---------------------------------------------------------------------------

class PurchaseOrderListSerializer(serializers.ModelSerializer):
    """
    Compact purchase order representation for list responses.

    Shows only the key fields needed for a summary table view.
    """

    supplier_name = serializers.CharField(
        source="supplier.name",
        read_only=True,
        default=None,
    )

    class Meta:
        model = PurchaseOrder
        fields = [
            "id",
            "order_number",
            "supplier_name",
            "status",
            "expected_delivery_date",
            "created_at",
        ]


class PurchaseOrderDetailSerializer(serializers.ModelSerializer):
    """
    Full purchase order representation for retrieve responses.

    Includes nested line items with product details.
    """

    supplier_name = serializers.CharField(
        source="supplier.name",
        read_only=True,
        default=None,
    )
    items = PurchaseOrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            "id",
            "order_number",
            "supplier",
            "supplier_name",
            "status",
            "expected_delivery_date",
            "notes",
            "items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "order_number", "status", "created_at", "updated_at"]


# ---------------------------------------------------------------------------
# Order write serializers
# ---------------------------------------------------------------------------

class PurchaseOrderCreateSerializer(serializers.Serializer):
    """
    Input for POST /suppliers/orders/.

    supplier_id is optional so orders can be created before the supplier
    is finalised. At least one item is required.
    """

    supplier_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    expected_delivery_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = PurchaseOrderItemWriteSerializer(many=True)

    def validate_supplier_id(self, value: int):
        if value is not None:
            from suppliers.selectors.supplier_selector import SupplierSelector
            from suppliers.exceptions.supplier_exceptions import SupplierNotFoundError
            try:
                SupplierSelector.get_supplier_by_id(value)
            except SupplierNotFoundError:
                raise serializers.ValidationError("Supplier not found.")
        return value

    def validate_items(self, value: list) -> list:
        if not value:
            raise serializers.ValidationError("At least one item is required.")
        product_ids = [item["product_id"] for item in value]
        if len(product_ids) != len(set(product_ids)):
            raise serializers.ValidationError(
                "Duplicate products are not allowed in a single order."
            )
        return value


class PurchaseOrderUpdateSerializer(serializers.Serializer):
    """
    Input for PATCH /suppliers/orders/<pk>/.

    All fields are optional. When items is provided the entire item list
    is replaced atomically — no partial item edits.
    Only orders in DRAFT status can be updated (enforced in the service).
    """

    supplier_id = serializers.IntegerField(required=False, allow_null=True)
    expected_delivery_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    items = PurchaseOrderItemWriteSerializer(many=True, required=False)

    def validate_supplier_id(self, value: int):
        if value is not None:
            from suppliers.selectors.supplier_selector import SupplierSelector
            from suppliers.exceptions.supplier_exceptions import SupplierNotFoundError
            try:
                SupplierSelector.get_supplier_by_id(value)
            except SupplierNotFoundError:
                raise serializers.ValidationError("Supplier not found.")
        return value

    def validate_items(self, value: list) -> list:
        if value is not None and len(value) == 0:
            raise serializers.ValidationError("Items list cannot be empty.")
        if value:
            product_ids = [item["product_id"] for item in value]
            if len(product_ids) != len(set(product_ids)):
                raise serializers.ValidationError(
                    "Duplicate products are not allowed in a single order."
                )
        return value
