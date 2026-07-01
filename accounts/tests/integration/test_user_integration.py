"""
Integration tests for user workflows.

Tests the full vertical slice: service → selector → database.
Each test verifies that the layers work correctly together and
that state is persisted and retrievable as expected.
"""

import pytest

from accounts.models.user import User
from accounts.models.profile import UserProfile
from accounts.services.user_service import UserService
from accounts.services.auth_service import AuthService
from accounts.selectors.user_selector import UserSelector
from accounts.exceptions.user_exceptions import UserNotFoundError
from accounts.exceptions.auth_exceptions import InvalidCredentialsError
from accounts.exceptions.user_exceptions import UserDeactivatedError


# ---------------------------------------------------------------------------
# User creation workflow
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserCreationWorkflow:
    """Create user → verify DB state and automatic profile creation."""

    def test_create_user_record_persists_to_database(self):
        UserService.create_user({
            "email": "integration@example.com",
            "password": "IntPass1!",
            "first_name": "Integration",
            "last_name": "Test",
        })
        assert User.objects.filter(email="integration@example.com").exists()

    def test_create_user_automatically_creates_profile_via_signal(self):
        user = UserService.create_user({
            "email": "integration@example.com",
            "password": "IntPass1!",
            "first_name": "Integration",
            "last_name": "Test",
        })
        assert UserProfile.objects.filter(user=user).exists()

    def test_created_profile_fields_are_empty_by_default(self):
        user = UserService.create_user({
            "email": "integration@example.com",
            "password": "IntPass1!",
            "first_name": "Integration",
            "last_name": "Test",
        })
        profile = UserProfile.objects.get(user=user)
        assert profile.phone_number == ""
        assert profile.address == ""
        assert profile.avatar.name is None

    def test_created_user_can_log_in_immediately(self):
        UserService.create_user({
            "email": "integration@example.com",
            "password": "IntPass1!",
            "first_name": "Integration",
            "last_name": "Test",
        })
        tokens = AuthService.login("integration@example.com", "IntPass1!")
        assert "access" in tokens
        assert "refresh" in tokens

    def test_create_user_with_role_is_persisted(self, admin_role):
        user = UserService.create_user({
            "email": "integration@example.com",
            "password": "IntPass1!",
            "first_name": "Integration",
            "last_name": "Test",
            "role_id": admin_role.pk,
        })
        # Reload from DB to confirm FK was stored.
        user.refresh_from_db()
        assert user.role_id == admin_role.pk


# ---------------------------------------------------------------------------
# User update workflow
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserUpdateWorkflow:
    """Update user + profile → verify both rows in the DB."""

    def test_updating_user_fields_persists_to_user_table(self, regular_user):
        UserService.update_user(regular_user.pk, {"first_name": "Updated"})
        regular_user.refresh_from_db()
        assert regular_user.first_name == "Updated"

    def test_updating_profile_fields_persists_to_profile_table(self, regular_user):
        UserService.update_user(regular_user.pk, {"phone_number": "+12025550101"})
        profile = UserProfile.objects.get(user=regular_user)
        assert profile.phone_number == "+12025550101"

    def test_update_user_and_profile_atomically(self, regular_user):
        UserService.update_user(
            regular_user.pk,
            {"first_name": "Alice", "address": "1 Test Lane"},
        )
        regular_user.refresh_from_db()
        profile = UserProfile.objects.get(user=regular_user)
        assert regular_user.first_name == "Alice"
        assert profile.address == "1 Test Lane"

    def test_selector_returns_fresh_data_after_update(self, regular_user):
        UserService.update_user(regular_user.pk, {"last_name": "Refreshed"})
        user = UserSelector.get_user_by_id(regular_user.pk)
        assert user.last_name == "Refreshed"


# ---------------------------------------------------------------------------
# Deactivation workflow
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserDeactivationWorkflow:
    """Deactivate user → verify login is blocked."""

    def test_deactivated_user_cannot_log_in(self, regular_user):
        UserService.deactivate_user(regular_user.pk)
        with pytest.raises(UserDeactivatedError):
            AuthService.login("user@example.com", "UserPass1!")

    def test_deactivated_user_is_still_retrievable_by_admin(self, regular_user):
        UserService.deactivate_user(regular_user.pk)
        user = UserSelector.get_user_by_id(regular_user.pk)
        assert user.is_active is False

    def test_deactivation_does_not_delete_user_record(self, regular_user):
        UserService.deactivate_user(regular_user.pk)
        assert User.objects.filter(pk=regular_user.pk).exists()


# ---------------------------------------------------------------------------
# Password change workflow
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestPasswordChangeWorkflow:
    """Change password → old credentials rejected, new ones accepted."""

    def test_new_password_works_after_change(self, regular_user):
        UserService.change_password(
            user_id=regular_user.pk,
            old_password="UserPass1!",
            new_password="BrandNew2@",
        )
        tokens = AuthService.login("user@example.com", "BrandNew2@")
        assert "access" in tokens

    def test_old_password_is_rejected_after_change(self, regular_user):
        UserService.change_password(
            user_id=regular_user.pk,
            old_password="UserPass1!",
            new_password="BrandNew2@",
        )
        with pytest.raises(InvalidCredentialsError):
            AuthService.login("user@example.com", "UserPass1!")
