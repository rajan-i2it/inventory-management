"""
Sales order DRF permissions.
"""

from rest_framework.permissions import BasePermission

# Role names that grant sales-management privileges.
_MANAGER_ROLES = ("Admin", "Manager")


class CanManageSalesOrders(BasePermission):
    """
    Allow access to authenticated users whose role is 'Admin' or 'Manager'.

    Applied to create, confirm, and cancel actions.
    Read-only operations are handled separately with IsAuthenticated.
    """

    message = "You do not have permission to manage sales orders."

    def has_permission(self, request, view) -> bool:
        return (
            bool(request.user)
            and request.user.is_authenticated
            and request.user.role_id is not None
            and request.user.role.name in _MANAGER_ROLES
        )


class CanFulfilOrders(BasePermission):
    """
    Allow access to authenticated users whose role is 'Admin' or 'Manager'.

    Kept as a separate permission class from CanManageSalesOrders so future
    requirements (e.g. a dedicated Warehouse role) can tighten this gate
    independently without touching the manage permission.
    """

    message = "You do not have permission to fulfil orders."

    def has_permission(self, request, view) -> bool:
        return (
            bool(request.user)
            and request.user.is_authenticated
            and request.user.role_id is not None
            and request.user.role.name in _MANAGER_ROLES
        )
