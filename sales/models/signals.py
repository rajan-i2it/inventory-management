"""
Sales signal handlers.

TODO: Register post-save signal on SalesOrder to trigger inventory reduction
when status transitions to FULFILLED.
"""

# from django.db.models.signals import post_save
# from django.dispatch import receiver
# from sales.models.order import SalesOrder

# @receiver(post_save, sender=SalesOrder)
# def on_order_fulfilled(sender, instance, **kwargs):
#     """Trigger inventory reduction when an order is fulfilled."""
#     pass
