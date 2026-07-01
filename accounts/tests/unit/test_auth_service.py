"""
Unit tests for AuthService.

Each test exercises one AuthService method against a real in-memory DB.
"""

import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.services.auth_service import AuthService
from accounts.exceptions.auth_exceptions import InvalidCredentialsError, TokenInvalidError
from accounts.exceptions.user_exceptions import UserDeactivatedError


@pytest.mark.django_db
class TestAuthServiceLogin:
    """Tests for AuthService.login()."""

    def test_login_success_returns_access_and_refresh_tokens(self, regular_user):
        tokens = AuthService.login(email="user@example.com", password="UserPass1!")

        assert "access" in tokens
        assert "refresh" in tokens
        assert isinstance(tokens["access"], str)
        assert isinstance(tokens["refresh"], str)

    def test_login_wrong_password_raises_invalid_credentials(self, regular_user):
        with pytest.raises(InvalidCredentialsError):
            AuthService.login(email="user@example.com", password="WrongPassword1!")

    def test_login_unknown_email_raises_invalid_credentials(self, regular_user):
        with pytest.raises(InvalidCredentialsError):
            AuthService.login(email="nobody@example.com", password="UserPass1!")

    def test_login_bad_email_and_bad_password_raise_same_error(self, regular_user):
        """Both failure cases must return the same error to prevent email enumeration."""
        with pytest.raises(InvalidCredentialsError):
            AuthService.login(email="nobody@example.com", password="irrelevant")

        with pytest.raises(InvalidCredentialsError):
            AuthService.login(email="user@example.com", password="wrong")

    def test_login_deactivated_user_raises_deactivated_error(self, inactive_user):
        with pytest.raises(UserDeactivatedError):
            AuthService.login(email="inactive@example.com", password="InactivePass1!")


@pytest.mark.django_db
class TestAuthServiceLogout:
    """Tests for AuthService.logout()."""

    def test_logout_with_valid_token_succeeds(self, regular_user):
        refresh = RefreshToken.for_user(regular_user)
        # Should complete without raising.
        AuthService.logout(str(refresh))

    def test_logout_with_invalid_token_raises_token_invalid_error(self):
        with pytest.raises(TokenInvalidError):
            AuthService.logout("this.is.not.a.valid.token")

    def test_logout_blacklisted_token_cannot_be_used_again(self, regular_user):
        """A token that has already been blacklisted must be rejected on reuse."""
        refresh = RefreshToken.for_user(regular_user)
        token_str = str(refresh)

        AuthService.logout(token_str)

        with pytest.raises(TokenInvalidError):
            AuthService.logout(token_str)


@pytest.mark.django_db
class TestAuthServiceRefreshToken:
    """Tests for AuthService.refresh_token()."""

    def test_refresh_returns_new_access_and_refresh_tokens(self, regular_user):
        refresh = RefreshToken.for_user(regular_user)
        tokens = AuthService.refresh_token(str(refresh))

        assert "access" in tokens
        assert "refresh" in tokens

    def test_refresh_returns_different_tokens_than_original(self, regular_user):
        """Token rotation must produce a new refresh token, not return the same one."""
        refresh = RefreshToken.for_user(regular_user)
        original_refresh = str(refresh)

        tokens = AuthService.refresh_token(original_refresh)

        assert tokens["refresh"] != original_refresh

    def test_refresh_old_token_is_blacklisted_after_rotation(self, regular_user):
        """After rotation the original refresh token must be invalidated."""
        refresh = RefreshToken.for_user(regular_user)
        original_refresh = str(refresh)

        AuthService.refresh_token(original_refresh)

        with pytest.raises(TokenInvalidError):
            AuthService.refresh_token(original_refresh)

    def test_refresh_invalid_token_raises_token_invalid_error(self):
        with pytest.raises(TokenInvalidError):
            AuthService.refresh_token("not.a.valid.token")
