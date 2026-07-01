"""
Common permissions package.

Reusable DRF permission classes shared across all applications.
"""

from common.permissions.base_permissions import IsAuthenticatedAndActive, ReadOnly

__all__ = ["IsAuthenticatedAndActive", "ReadOnly"]
