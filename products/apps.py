"""
Products application configuration.

Responsible for:
- Product Management (CRUD for product catalogue)
- Category Management (hierarchical product categories)
- Inventory Tracking (stock levels, thresholds, adjustments)
"""

from django.apps import AppConfig


class ProductsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "products"
    verbose_name = "Products"

    def ready(self):
        import products.models.signals  # noqa: F401
