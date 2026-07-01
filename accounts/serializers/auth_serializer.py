"""
Authentication serializers.

Handles input validation for login, token refresh, and password change.
These are plain Serializers — no model binding needed.
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from accounts.validators.password_validator import PasswordStrengthValidator


class LoginSerializer(serializers.Serializer):
    """Input for POST /auth/login/ — credentials only."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class TokenRefreshSerializer(serializers.Serializer):
    """Input for POST /auth/token/refresh/ — a single refresh token string."""

    refresh = serializers.CharField()


class ChangePasswordSerializer(serializers.Serializer):
    """
    Input for POST /users/me/change-password/.

    All three fields are write-only; none appear in any response body.
    """

    old_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_new_password(self, value: str) -> str:
        """Enforce password complexity rules on the new password."""
        try:
            PasswordStrengthValidator().validate(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return value

    def validate(self, attrs: dict) -> dict:
        """Confirm the two new-password fields match before proceeding."""
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "The two password fields do not match."}
            )
        return attrs
