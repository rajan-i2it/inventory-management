"""
Products signal handlers.

Registered via ProductsConfig.ready() in apps.py.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender="products.Product")
def create_inventory_record(sender, instance, created: bool, **kwargs) -> None:
    """Auto-create an InventoryRecord when a new Product is saved."""
    if created:
        from products.models.inventory import InventoryRecord
        InventoryRecord.objects.create(product=instance)
