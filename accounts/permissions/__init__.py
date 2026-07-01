"""
Accounts permissions package.

Custom DRF permission classes for the accounts domain.
"""

from accounts.permissions.is_admin import IsAdminUser
from accounts.permissions.is_owner import IsOwnerOrAdmin

__all__ = ["IsAdminUser", "IsOwnerOrAdmin"]
