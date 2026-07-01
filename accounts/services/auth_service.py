"""
Authentication service.

Thin wrapper around simplejwt for token issuance, rotation, and blacklisting.
All credential validation logic lives here — never in views.
"""

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from accounts.selectors.user_selector import UserSelector
from accounts.exceptions.auth_exceptions import InvalidCredentialsError, TokenInvalidError
from accounts.exceptions.user_exceptions import UserDeactivatedError, UserNotFoundError


class AuthService:
    """Business logic for JWT-based authentication."""

    @staticmethod
    def login(email: str, password: str) -> dict:
        """
        Validate credentials and return a JWT access/refresh token pair.

        Both "email not found" and "wrong password" return the same
        InvalidCredentialsError to prevent email enumeration.

        Args:
            email:    The user's email address.
            password: The plain-text password to verify.

        Returns:
            {"access": "<token>", "refresh": "<token>"}

        Raises:
            InvalidCredentialsError: If email or password is incorrect.
            UserDeactivatedError:    If the account is inactive.
        """
        try:
            user = UserSelector.get_user_by_email(email)
        except UserNotFoundError:
            raise InvalidCredentialsError()

        if not user.is_active:
            raise UserDeactivatedError()

        if not user.check_password(password):
            raise InvalidCredentialsError()

        refresh = RefreshToken.for_user(user)
        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }

    @staticmethod
    def refresh_token(refresh: str) -> dict:
        """
        Rotate a refresh token: blacklist the old one and issue a fresh pair.

        Matches the behaviour of simplejwt's built-in TokenRefreshView when
        ROTATE_REFRESH_TOKENS and BLACKLIST_AFTER_ROTATION are both True.

        Args:
            refresh: The current refresh token string from the client.

        Returns:
            {"access": "<new_token>", "refresh": "<new_token>"}

        Raises:
            TokenInvalidError: If the token is expired, malformed, or blacklisted.
        """
        try:
            token = RefreshToken(refresh)
            # Blacklist the incoming token before issuing a replacement.
            token.blacklist()
            # Stamp new jti / expiry so the outgoing token is a fresh one.
            token.set_jti()
            token.set_exp()
            token.set_iat()
            return {
                "access": str(token.access_token),
                "refresh": str(token),
            }
        except TokenError:
            raise TokenInvalidError()

    @staticmethod
    def logout(refresh: str) -> None:
        """
        Blacklist the refresh token, preventing further use.

        Args:
            refresh: The client's current refresh token string.

        Raises:
            TokenInvalidError: If the token is already blacklisted or malformed.
        """
        try:
            token = RefreshToken(refresh)
            token.blacklist()
        except TokenError:
            raise TokenInvalidError()
