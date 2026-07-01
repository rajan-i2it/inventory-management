"""
Suppliers application configuration.

Responsible for:
- Supplier Management (CRUD for supplier records)
- Supplier Contacts (multiple contacts per supplier)
"""

from django.apps import AppConfig


class SuppliersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "suppliers"
    verbose_name = "Suppliers"

    def ready(self):
        import suppliers.models.signals  # noqa: F401
