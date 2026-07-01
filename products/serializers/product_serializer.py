"""
Product serializers.

Four public serializers cover the full product lifecycle:
  ProductListSerializer   — compact read (list endpoint)
  ProductDetailSerializer — full read (retrieve endpoint, includes inventory)
  ProductCreateSerializer — write input for product creation
  ProductUpdateSerializer — write input for partial product updates
"""

from rest_framework import serializers

from products.models.product import Product
from products.serializers.category_serializer import CategorySerializer
from products.serializers.inventory_serializer import InventoryRecordSerializer
from products.validators.product_validator import ProductValidator


# ---------------------------------------------------------------------------
# Read serializers
# ---------------------------------------------------------------------------

class ProductListSerializer(serializers.ModelSerializer):
    """
    Compact product representation for list responses.

    Avoids the overhead of nested objects — uses flat category_name instead.
    """

    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
        default=None,
    )

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "sku",
            "category_name",
            "unit_price",
            "unit_of_measure",
            "is_active",
        ]


class ProductDetailSerializer(serializers.ModelSerializer):
    """
    Full product representation for retrieve responses.

    Includes nested category and a snapshot of the inventory record.
    """

    category = CategorySerializer(read_only=True)
    inventory = InventoryRecordSerializer(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "sku",
            "description",
            "category",
            "unit_price",
            "cost_price",
            "unit_of_measure",
            "is_active",
            "inventory",
            "created_at",
            "updated_at",
        ]


# ---------------------------------------------------------------------------
# Write serializers
# ---------------------------------------------------------------------------

class ProductCreateSerializer(serializers.Serializer):
    """
    Input for POST /products/.

    category_id are optional FK references passed as
    plain integers so the serializer stays decoupled from the suppliers
    app (which may not yet be installed).
    """

    name = serializers.CharField(max_length=200)
    sku = serializers.CharField(max_length=50)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    category_id = serializers.IntegerField(required=False, allow_null=True)
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    cost_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    unit_of_measure = serializers.ChoiceField(
        choices=Product.UnitOfMeasure.choices,
        default=Product.UnitOfMeasure.PIECE,
    )

    def validate_sku(self, value: str) -> str:
        """Validate SKU format and uniqueness."""
        ProductValidator.validate_sku_format(value)
        ProductValidator.validate_sku_unique(value)
        return value.upper()

    def validate_category_id(self, value: int):
        """Verify the category exists."""
        if value is not None:
            from products.selectors.category_selector import CategorySelector
            from products.exceptions.category_exceptions import CategoryNotFoundError
            try:
                CategorySelector.get_category_by_id(value)
            except CategoryNotFoundError:
                raise serializers.ValidationError("Category not found.")
        return value


class ProductUpdateSerializer(serializers.Serializer):
    """
    Input for PATCH /products/<pk>/.

    All fields are optional — only supplied fields are written.
    SKU format is validated here; uniqueness (with exclude) is enforced
    inside ProductService.update_product().
    """

    name = serializers.CharField(max_length=200, required=False)
    sku = serializers.CharField(max_length=50, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    category_id = serializers.IntegerField(required=False, allow_null=True)
    unit_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0, required=False
    )
    cost_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0, required=False
    )
    unit_of_measure = serializers.ChoiceField(
        choices=Product.UnitOfMeasure.choices,
        required=False,
    )
    is_active = serializers.BooleanField(required=False)

    def validate_sku(self, value: str) -> str:
        """Validate SKU format only; uniqueness is checked in the service with exclude_id."""
        ProductValidator.validate_sku_format(value)
        return value.upper()

    def validate_category_id(self, value: int):
        """Verify the category exists."""
        if value is not None:
            from products.selectors.category_selector import CategorySelector
            from products.exceptions.category_exceptions import CategoryNotFoundError
            try:
                CategorySelector.get_category_by_id(value)
            except CategoryNotFoundError:
                raise serializers.ValidationError("Category not found.")
        return value
