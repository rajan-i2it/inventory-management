"""
Role service.

All write operations for the Role model live here.
"""

from accounts.models.role import Role
from accounts.selectors.role_selector import RoleSelector
from common.exceptions.base_exceptions import ValidationException


class RoleService:
    """Business logic for Role management."""

    @staticmethod
    def create_role(data: dict) -> Role:
        """
        Create a new role.

        Args:
            data: Validated data from RoleSerializer (name, description).

        Returns:
            The newly created Role instance.
        """
        return Role.objects.create(**data)

    @staticmethod
    def update_role(role_id: int, data: dict) -> Role:
        """
        Update an existing role's name and/or description.

        Args:
            role_id: Primary key of the role to update.
            data:    Validated partial data from RoleSerializer.

        Returns:
            The updated Role instance.

        Raises:
            RoleNotFoundError: If no role with the given ID exists.
        """
        role = RoleSelector.get_role_by_id(role_id)
        for field, value in data.items():
            setattr(role, field, value)
        role.save(update_fields=list(data.keys()) + ["updated_at"])
        return role

    @staticmethod
    def delete_role(role_id: int) -> None:
        """
        Permanently delete a role.

        Raises:
            RoleNotFoundError:  If no role with the given ID exists.
            ValidationException: If one or more users are still assigned to
                                 this role (to prevent orphaned access control).
        """
        role = RoleSelector.get_role_by_id(role_id)

        if role.users.exists():
            raise ValidationException(
                "Cannot delete a role that is still assigned to one or more users. "
                "Re-assign or remove those users first."
            )

        role.delete()
