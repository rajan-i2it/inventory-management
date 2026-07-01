"""
Password strength validator.

Compatible with Django's AUTH_PASSWORD_VALIDATORS interface so it can be
registered in settings and called by management commands (createsuperuser)
as well as directly from serializers.
"""

import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class PasswordStrengthValidator:
    """
    Enforces password complexity beyond Django's built-in validators.

    Rules:
    - Minimum 8 characters
    - At least one uppercase letter  (A-Z)
    - At least one lowercase letter  (a-z)
    - At least one digit             (0-9)
    - At least one special character (non-alphanumeric)
    """

    def __init__(self, min_length: int = 8) -> None:
        self.min_length = min_length

    def validate(self, password: str, user=None) -> None:
        """
        Raise ValidationError listing all unmet requirements at once so the
        user can fix everything in a single attempt.
        """
        errors = []

        if len(password) < self.min_length:
            errors.append(
                _("Password must be at least %(min)d characters long.")
                % {"min": self.min_length}
            )
        if not re.search(r"[A-Z]", password):
            errors.append(_("Password must contain at least one uppercase letter."))
        if not re.search(r"[a-z]", password):
            errors.append(_("Password must contain at least one lowercase letter."))
        if not re.search(r"\d", password):
            errors.append(_("Password must contain at least one digit."))
        if not re.search(r"[^A-Za-z0-9]", password):
            errors.append(_("Password must contain at least one special character."))

        if errors:
            raise ValidationError(errors)

    def get_help_text(self) -> str:
        return _(
            "Your password must be at least %(min)d characters long and include "
            "an uppercase letter, a lowercase letter, a digit, and a special character."
        ) % {"min": self.min_length}
