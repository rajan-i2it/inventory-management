"""
Accounts signal handlers.

Registered via AccountsConfig.ready() in apps.py.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender="accounts.User")
def create_user_profile(sender, instance, created: bool, **kwargs) -> None:
    """Create a UserProfile automatically when a new User is saved."""
    if created:
        from accounts.models.profile import UserProfile
        UserProfile.objects.create(user=instance)
