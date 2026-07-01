"""
Shared base permission classes.
"""

from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAuthenticatedAndActive(BasePermission):
    """
    Allow access only to authenticated users with is_active=True.

    TODO: Check request.user.is_authenticated and request.user.is_active.
    """

    message = "Authentication required or account is inactive."

    def has_permission(self, request, view) -> bool:
        # TODO: Implement
        return False


class ReadOnly(BasePermission):
    """
    Allow read-only access to any request method in SAFE_METHODS (GET, HEAD, OPTIONS).
    Combine with other permissions for write protection.
    """

    def has_permission(self, request, view) -> bool:
        return request.method in SAFE_METHODS
