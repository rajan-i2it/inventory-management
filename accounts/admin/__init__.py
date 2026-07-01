"""
Accounts admin registrations.

Registers accounts models with the Django admin interface.
"""

from accounts.admin.user_admin import UserAdmin
from accounts.admin.role_admin import RoleAdmin

__all__ = ["UserAdmin", "RoleAdmin"]
