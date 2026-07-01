"""
Sales application configuration.

Responsible for:
- Sales Orders (create, confirm, cancel, fulfil orders)
- Order Items (line items within a sales order)
- Inventory Reduction Workflow (decrement stock on order fulfilment)
"""

from django.apps import AppConfig


class SalesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "sales"
    verbose_name = "Sales"

    def ready(self):
        import sales.models.signals  # noqa: F401
