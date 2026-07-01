"""
Shared pytest fixtures for all accounts tests.

Fixtures are automatically discovered by pytest for every test file
under accounts/tests/ (including subdirectories).
"""

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models.role import Role
from accounts.models.user import User


# ---------------------------------------------------------------------------
# Domain object fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_role():
    return Role.objects.create(name="Admin", description="Full system access.")


@pytest.fixture
def staff_role():
    return Role.objects.create(name="Staff", description="Standard staff access.")


@pytest.fixture
def admin_user(admin_role):
    return User.objects.create_user(
        email="admin@example.com",
        password="AdminPass1!",
        first_name="Alice",
        last_name="Admin",
        role=admin_role,
        is_staff=True,
    )


@pytest.fixture
def regular_user():
    return User.objects.create_user(
        email="user@example.com",
        password="UserPass1!",
        first_name="Bob",
        last_name="User",
    )


@pytest.fixture
def inactive_user():
    return User.objects.create_user(
        email="inactive@example.com",
        password="InactivePass1!",
        first_name="Carl",
        last_name="Inactive",
        is_active=False,
    )


# ---------------------------------------------------------------------------
# API client fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def api_client():
    """Unauthenticated DRF test client."""
    return APIClient()


@pytest.fixture
def admin_api_client(admin_user):
    """DRF test client authenticated as the admin_user fixture."""
    client = APIClient()
    refresh = RefreshToken.for_user(admin_user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(refresh.access_token)}")
    return client


@pytest.fixture
def regular_api_client(regular_user):
    """DRF test client authenticated as the regular_user fixture."""
    client = APIClient()
    refresh = RefreshToken.for_user(regular_user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(refresh.access_token)}")
    return client


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def get_access_token(user: User) -> str:
    """Return a fresh JWT access token string for the given user."""
    return str(RefreshToken.for_user(user).access_token)


def get_token_pair(user: User) -> dict:
    """Return {'access': '...', 'refresh': '...'} for the given user."""
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}
