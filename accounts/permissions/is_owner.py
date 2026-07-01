"""
IsOwnerOrAdmin permission.

Grants object-level access to the resource owner or any admin user.
"""

from rest_framework.permissions import BasePermission
from accounts.permissions.is_admin import ADMIN_ROLE_NAME


class IsOwnerOrAdmin(BasePermission):
    """
    Allow access when the requesting user is either:
      - The user object being accessed (owner), or
      - A user whose role is 'Admin'.

    This is an object-level permission; always pair it with IsAuthenticated
    at the view level so unauthenticated requests are rejected before
    has_object_permission is reached.
    """

    message = "You do not have permission to access this resource."

    def has_object_permission(self, request, view, obj) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False

        # Owner: the requesting user is the resource being accessed.
        if obj.pk == request.user.pk:
            return True

        # Admin fallback.
        return (
            request.user.role_id is not None
            and request.user.role.name == ADMIN_ROLE_NAME
        )
