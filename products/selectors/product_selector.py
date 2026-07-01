"""
Product selectors.

Read-only ORM queries for the Product model.
No business logic lives here — only data retrieval.
"""

from django.db.models import QuerySet

from products.models.product import Product
from products.exceptions.product_exceptions import ProductNotFoundError


class ProductSelector:
    """Read-only query helpers for Product retrieval."""

    @staticmethod
    def get_product_by_id(product_id: int) -> Product:
        """
        Return a Product by primary key with category, supplier, and inventory
        pre-fetched in a single query.

        Raises:
            ProductNotFoundError: If no product with the given ID exists.
        """
        try:
            return (
                Product.objects
                .select_related("category", "supplier", "inventory")
                .get(pk=product_id)
            )
        except Product.DoesNotExist:
            raise ProductNotFoundError()

    @staticmethod
    def get_product_by_sku(sku: str) -> Product:
        """
        Return a Product by SKU (case-insensitive) with related data pre-fetched.

        Raises:
            ProductNotFoundError: If no product with the given SKU exists.
        """
        try:
            return (
                Product.objects
                .select_related("category", "supplier", "inventory")
                .get(sku__iexact=sku)
            )
        except Product.DoesNotExist:
            raise ProductNotFoundError()

    @staticmethod
    def get_all_products() -> QuerySet:
        """
        Return a base QuerySet of all products with related data pre-fetched.

        The view layer applies DRF filter backends (search, ordering,
        django-filters) and pagination on top of this QuerySet.
        """
        return (
            Product.objects
            .select_related("category", "supplier")
            .order_by("name")
        )

    @staticmethod
    def get_products_by_category(category_id: int) -> QuerySet:
        """Return all active products belonging to a specific category."""
        return (
            Product.objects
            .select_related("category", "supplier")
            .filter(category_id=category_id, is_active=True)
            .order_by("name")
        )

    @staticmethod
    def sku_exists(sku: str, exclude_id: int = None) -> bool:
        """
        Return True if the SKU is already in use.

        Args:
            sku:        SKU to check (case-insensitive).
            exclude_id: PK of the product to exclude (used on updates so a
                        product can be saved with its own unchanged SKU).
        """
        qs = Product.objects.filter(sku__iexact=sku)
        if exclude_id is not None:
            qs = qs.exclude(pk=exclude_id)
        return qs.exists()
