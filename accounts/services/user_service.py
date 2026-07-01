"""
User service.

All write operations for the User and UserProfile models live here.
Views call this service; the service calls selectors for lookups.
"""

from django.db import transaction

from accounts.models.user import User
from accounts.selectors.user_selector import UserSelector
from accounts.selectors.role_selector import RoleSelector
from accounts.exceptions.auth_exceptions import InvalidCredentialsError

# Fields that belong to the User table vs the UserProfile table.
_USER_FIELDS = {"first_name", "last_name"}
_PROFILE_FIELDS = {"phone_number", "avatar", "address"}


class UserService:
    """Business logic for user management."""

    @staticmethod
    def create_user(data: dict) -> User:
        """
        Create a new user account.

        The UserProfile is created automatically by the post_save signal.
        Email uniqueness is enforced in UserCreateSerializer before this
        method is called, so no duplicate check is needed here.

        Args:
            data: Validated data from UserCreateSerializer.

        Returns:
            The newly created User instance.
        """
        user = User.objects.create_user(
            email=data["email"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            role_id=data.get("role_id"),
        )
        return user

    @staticmethod
    def update_user(user_id: int, data: dict) -> User:
        """
        Update a user's own fields and/or their profile fields atomically.

        Accepts a flat dict from UserUpdateSerializer and splits it between
        the User table (_USER_FIELDS) and the UserProfile table (_PROFILE_FIELDS).
        Only fields present in `data` are written — absent keys are untouched.

        Args:
            user_id: Primary key of the user to update.
            data:    Validated partial data from UserUpdateSerializer.

        Returns:
            The refreshed User instance (with updated profile pre-fetched).

        Raises:
            UserNotFoundError: If no user with the given ID exists.
        """
        user = UserSelector.get_user_by_id(user_id)

        user_data = {k: v for k, v in data.items() if k in _USER_FIELDS}
        profile_data = {k: v for k, v in data.items() if k in _PROFILE_FIELDS}

        with transaction.atomic():
            if user_data:
                for field, value in user_data.items():
                    setattr(user, field, value)
                user.save(update_fields=list(user_data.keys()) + ["updated_at"])

            if profile_data:
                profile = user.profile
                for field, value in profile_data.items():
                    setattr(profile, field, value)
                profile.save(update_fields=list(profile_data.keys()) + ["updated_at"])

        # Re-fetch to return a fully up-to-date instance with related data.
        return UserSelector.get_user_by_id(user_id)

    @staticmethod
    def deactivate_user(user_id: int) -> User:
        """
        Soft-deactivate a user account (sets is_active=False).

        The user record is never deleted. Deactivated users cannot log in.

        Args:
            user_id: Primary key of the user to deactivate.

        Returns:
            The updated User instance.

        Raises:
            UserNotFoundError: If no user with the given ID exists.
        """
        user = UserSelector.get_user_by_id(user_id)
        user.is_active = False
        user.save(update_fields=["is_active", "updated_at"])
        return user

    @staticmethod
    def assign_role(user_id: int, role_id: int) -> User:
        """
        Assign a role to a user.

        Args:
            user_id: Primary key of the target user.
            role_id: Primary key of the role to assign.

        Returns:
            The updated User instance.

        Raises:
            UserNotFoundError: If the user does not exist.
            RoleNotFoundError: If the role does not exist.
        """
        user = UserSelector.get_user_by_id(user_id)
        role = RoleSelector.get_role_by_id(role_id)
        user.role = role
        user.save(update_fields=["role", "updated_at"])
        return user

    @staticmethod
    def change_password(user_id: int, old_password: str, new_password: str) -> None:
        """
        Change the authenticated user's password after verifying the old one.

        Password complexity is validated in ChangePasswordSerializer before
        this method is called. This method only verifies the old password
        and applies the change.

        Args:
            user_id:      Primary key of the requesting user.
            old_password: The user's current password for verification.
            new_password: The new plain-text password to set.

        Raises:
            UserNotFoundError:    If the user does not exist.
            InvalidCredentialsError: If old_password is incorrect.
        """
        user = UserSelector.get_user_by_id(user_id)

        if not user.check_password(old_password):
            raise InvalidCredentialsError()

        user.set_password(new_password)
        user.save(update_fields=["password", "updated_at"])
