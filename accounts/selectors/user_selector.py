"""
User selectors.

Read-only ORM queries for the User model.
No business logic lives here — only data retrieval.
"""

from django.db.models import QuerySet

from accounts.models.user import User
from accounts.exceptions.user_exceptions import UserNotFoundError


class UserSelector:
    """Read-only query helpers for User retrieval."""

    @staticmethod
    def get_user_by_id(user_id: int) -> User:
        """
        Return a User with role and profile pre-fetched.

        Raises:
            UserNotFoundError: If no user with the given ID exists.
        """
        try:
            return User.objects.select_related("profile").get(pk=user_id)
        except User.DoesNotExist:
            raise UserNotFoundError()

    @staticmethod
    def get_user_by_email(email: str) -> User:
        """
        Return a User by email (case-insensitive) with role pre-fetched.

        Raises:
            UserNotFoundError: If no user with the given email exists.
        """
        try:
            return User.objects.select_related("role").get(email__iexact=email)
        except User.DoesNotExist:
            raise UserNotFoundError()

    @staticmethod
    def email_exists(email: str, exclude_id: int = None) -> bool:
        """
        Return True if the email is already registered.

        Args:
            email:      Email address to check.
            exclude_id: Optionally exclude a specific user PK from the check
                        (used when updating an existing user's own email).
        """
        qs = User.objects.filter(email__iexact=email)
        if exclude_id is not None:
            qs = qs.exclude(pk=exclude_id)
        return qs.exists()

    @staticmethod
    def get_all_users() -> QuerySet:
        """
        Return a QuerySet of all users with role pre-fetched, ordered by email.

        The view layer applies DRF filter backends (search, ordering, django-filters)
        on top of this base QuerySet.
        """
        return User.objects.select_related("role").order_by("email")

    @staticmethod
    def get_users_by_role(role_id: int) -> QuerySet:
        """Return all users assigned to a specific role."""
        return (
            User.objects.select_related("role")
            .filter(role_id=role_id)
            .order_by("email")
        )
