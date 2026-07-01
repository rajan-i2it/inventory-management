"""
Product-specific DRF permissions.
"""

from rest_framework.permissions import BasePermission

# Role names that grant product-management privileges.
_MANAGER_ROLES = ("Admin", "Manager")


class CanManageProducts(BasePermission):
    """
    Allow access to authenticated users whose role is 'Admin' or 'Manager'.

    Read-only (safe) operations are handled separately at the view level
    with IsAuthenticated. This permission is applied only to write methods.
    """

    message = "You do not have permission to manage products."

    def has_permission(self, request, view) -> bool:
        return (
            bool(request.user)
            and request.user.is_authenticated
            and request.user.role_id is not None
            and request.user.role.name in _MANAGER_ROLES
        )
