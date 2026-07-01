"""
IsAdminUser permission.

Grants access only to users whose assigned role name is ADMIN_ROLE_NAME.
"""

from rest_framework.permissions import BasePermission

# The exact role name that grants admin privileges.
# Must match the name seeded into the accounts_role table.
ADMIN_ROLE_NAME = "Admin"


class IsAdminUser(BasePermission):
    """
    Allow access only to authenticated users with the 'Admin' role.

    Checking role.name requires one extra SELECT (simplejwt loads User without
    select_related). This is acceptable — permission checks run once per request.
    """

    message = "You do not have administrator privileges."

    def _is_admin(self, user) -> bool:
        return (
            bool(user)
            and user.is_authenticated
            and user.role_id is not None
            and user.role.name == ADMIN_ROLE_NAME
        )

    def has_permission(self, request, view) -> bool:
        return self._is_admin(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        return self._is_admin(request.user)
