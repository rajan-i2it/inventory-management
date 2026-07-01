"""
Product service.

All write operations for the Product model live here.
Views call this service; the service calls selectors for lookups.
"""

from products.models.product import Product
from products.selectors.product_selector import ProductSelector
from products.validators.product_validator import ProductValidator


class ProductService:
    """Business logic for product management."""

    @staticmethod
    def create_product(data: dict) -> Product:
        """
        Create a new product.

        SKU format and uniqueness are validated here in addition to the
        serializer layer so the service remains safe when called outside
        of an HTTP request (management commands, tests, etc.).

        The corresponding InventoryRecord is created automatically by the
        post_save signal — no manual step required here.

        Args:
            data: Validated data from ProductCreateSerializer.

        Returns:
            The newly created Product instance.

        Raises:
            ProductAlreadyExistsError: If the SKU is already in use.
        """
        ProductValidator.validate_sku_format(data["sku"])
        ProductValidator.validate_sku_unique(data["sku"])

        return Product.objects.create(**data)

    @staticmethod
    def update_product(product_id: int, data: dict) -> Product:
        """
        Update an existing product.

        When the SKU is being changed, uniqueness is re-validated excluding
        the product's current record so it can be saved with its own SKU.

        Args:
            product_id: PK of the product to update.
            data:       Validated partial data from ProductUpdateSerializer.

        Returns:
            The updated Product instance (with related data pre-fetched).

        Raises:
            ProductNotFoundError:     If no product with the given ID exists.
            ProductAlreadyExistsError: If the new SKU is already taken.
        """
        product = ProductSelector.get_product_by_id(product_id)

        if "sku" in data:
            ProductValidator.validate_sku_format(data["sku"])
            ProductValidator.validate_sku_unique(data["sku"], exclude_product_id=product_id)

        for field, value in data.items():
            setattr(product, field, value)

        product.save(update_fields=list(data.keys()) + ["updated_at"])

        return ProductSelector.get_product_by_id(product_id)

    @staticmethod
    def archive_product(product_id: int) -> Product:
        """
        Soft-archive a product by setting is_active=False.

        The product record and its inventory record are preserved for
        historical reference (orders, reports).

        Args:
            product_id: PK of the product to archive.

        Returns:
            The updated Product instance.

        Raises:
            ProductNotFoundError: If no product with the given ID exists.
        """
        product = ProductSelector.get_product_by_id(product_id)
        product.is_active = False
        product.save(update_fields=["is_active", "updated_at"])
        return product
