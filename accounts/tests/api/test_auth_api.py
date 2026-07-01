"""
API tests for authentication endpoints.

Tests HTTP status codes, response envelope shape, and token behaviour.
"""

import pytest
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.tests.conftest import get_token_pair

LOGIN_URL = "/api/v1/accounts/auth/login/"
LOGOUT_URL = "/api/v1/accounts/auth/logout/"
REFRESH_URL = "/api/v1/accounts/auth/token/refresh/"


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestLoginAPI:
    """Tests for POST /api/v1/accounts/auth/login/"""

    def test_valid_credentials_return_200(self, api_client, regular_user):
        response = api_client.post(LOGIN_URL, {"email": "user@example.com", "password": "UserPass1!"})
        assert response.status_code == status.HTTP_200_OK

    def test_response_contains_access_and_refresh_tokens(self, api_client, regular_user):
        response = api_client.post(LOGIN_URL, {"email": "user@example.com", "password": "UserPass1!"})
        assert "access" in response.data["data"]
        assert "refresh" in response.data["data"]

    def test_response_has_success_envelope(self, api_client, regular_user):
        response = api_client.post(LOGIN_URL, {"email": "user@example.com", "password": "UserPass1!"})
        assert response.data["success"] is True
        assert "message" in response.data

    def test_wrong_password_returns_401(self, api_client, regular_user):
        response = api_client.post(LOGIN_URL, {"email": "user@example.com", "password": "WrongPass1!"})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_unknown_email_returns_401(self, api_client):
        response = api_client.post(LOGIN_URL, {"email": "nobody@example.com", "password": "SomePass1!"})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_unknown_email_and_wrong_password_return_same_status(self, api_client, regular_user):
        """Verify both failure modes return 401 (no email enumeration)."""
        r1 = api_client.post(LOGIN_URL, {"email": "ghost@example.com", "password": "irrelevant"})
        r2 = api_client.post(LOGIN_URL, {"email": "user@example.com", "password": "wrong"})
        assert r1.status_code == r2.status_code == status.HTTP_401_UNAUTHORIZED

    def test_missing_email_returns_400(self, api_client):
        response = api_client.post(LOGIN_URL, {"password": "UserPass1!"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_missing_password_returns_400(self, api_client):
        response = api_client.post(LOGIN_URL, {"email": "user@example.com"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_empty_body_returns_400(self, api_client):
        response = api_client.post(LOGIN_URL, {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data["success"] is False

    def test_deactivated_user_returns_403(self, api_client, inactive_user):
        response = api_client.post(
            LOGIN_URL,
            {"email": "inactive@example.com", "password": "InactivePass1!"},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestLogoutAPI:
    """Tests for POST /api/v1/accounts/auth/logout/"""

    def test_authenticated_user_can_logout(self, regular_api_client, regular_user):
        tokens = get_token_pair(regular_user)
        response = regular_api_client.post(LOGOUT_URL, {"refresh": tokens["refresh"]})
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_unauthenticated_request_returns_401(self, api_client, regular_user):
        tokens = get_token_pair(regular_user)
        response = api_client.post(LOGOUT_URL, {"refresh": tokens["refresh"]})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_invalid_refresh_token_returns_401(self, regular_api_client):
        response = regular_api_client.post(LOGOUT_URL, {"refresh": "not.a.valid.token"})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_missing_refresh_field_returns_400(self, regular_api_client):
        response = regular_api_client.post(LOGOUT_URL, {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ---------------------------------------------------------------------------
# Token Refresh
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestTokenRefreshAPI:
    """Tests for POST /api/v1/accounts/auth/token/refresh/"""

    def test_valid_refresh_token_returns_200(self, api_client, regular_user):
        tokens = get_token_pair(regular_user)
        response = api_client.post(REFRESH_URL, {"refresh": tokens["refresh"]})
        assert response.status_code == status.HTTP_200_OK

    def test_response_contains_new_access_and_refresh_tokens(self, api_client, regular_user):
        tokens = get_token_pair(regular_user)
        response = api_client.post(REFRESH_URL, {"refresh": tokens["refresh"]})
        assert "access" in response.data["data"]
        assert "refresh" in response.data["data"]

    def test_rotated_refresh_token_is_different_from_original(self, api_client, regular_user):
        tokens = get_token_pair(regular_user)
        response = api_client.post(REFRESH_URL, {"refresh": tokens["refresh"]})
        assert response.data["data"]["refresh"] != tokens["refresh"]

    def test_original_refresh_token_is_rejected_after_rotation(self, api_client, regular_user):
        """Using an already-rotated token must return 401."""
        tokens = get_token_pair(regular_user)
        api_client.post(REFRESH_URL, {"refresh": tokens["refresh"]})
        response = api_client.post(REFRESH_URL, {"refresh": tokens["refresh"]})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_invalid_token_returns_401(self, api_client):
        response = api_client.post(REFRESH_URL, {"refresh": "this.is.garbage"})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_missing_refresh_field_returns_400(self, api_client):
        response = api_client.post(REFRESH_URL, {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
