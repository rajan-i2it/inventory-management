"""
Role selectors.

Read-only ORM queries for the Role model.
No business logic lives here — only data retrieval.
"""

from accounts.models.role import Role
from accounts.exceptions.user_exceptions import RoleNotFoundError


class RoleSelector:
    """Read-only query helpers for Role retrieval."""

    @staticmethod
    def get_role_by_id(role_id: int) -> Role:
        """
        Return a Role by primary key.

        Raises:
            RoleNotFoundError: If no role with the given ID exists.
        """
        try:
            return Role.objects.get(pk=role_id)
        except Role.DoesNotExist:
            raise RoleNotFoundError()

    @staticmethod
    def get_all_roles() -> "QuerySet[Role]":
        """Return all roles ordered by name."""
        return Role.objects.all()

    @staticmethod
    def get_role_by_name(name: str) -> Role:
        """
        Return a Role by exact name (case-insensitive).

        Raises:
            RoleNotFoundError: If no role with the given name exists.
        """
        try:
            return Role.objects.get(name__iexact=name)
        except Role.DoesNotExist:
            raise RoleNotFoundError()
