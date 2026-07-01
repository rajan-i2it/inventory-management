"""
User-specific validators.

Called from serializers before data reaches the service layer.
"""

from accounts.exceptions.user_exceptions import UserAlreadyExistsError


class UserValidator:
    """Validation helpers for user domain data."""

    @staticmethod
    def validate_email_unique(email: str, exclude_user_id: int = None) -> None:
        """
        Raise UserAlreadyExistsError if the email is already registered.

        Args:
            email:           The email address to check.
            exclude_user_id: Primary key of a user to exclude from the check
                             (used during profile updates so the current user's
                             own email does not trigger a conflict).
        """
        from accounts.selectors.user_selector import UserSelector

        if UserSelector.email_exists(email, exclude_id=exclude_user_id):
            raise UserAlreadyExistsError()
