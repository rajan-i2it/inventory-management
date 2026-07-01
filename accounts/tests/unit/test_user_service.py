"""
Unit tests for UserService and RoleService.

Each test exercises one service method in isolation against
the in-memory SQLite test database.
"""

import pytest

from accounts.services.user_service import UserService
from accounts.services.role_service import RoleService
from accounts.models.user import User
from accounts.exceptions.user_exceptions import UserNotFoundError, RoleNotFoundError
from accounts.exceptions.auth_exceptions import InvalidCredentialsError
from common.exceptions.base_exceptions import ValidationException


# ---------------------------------------------------------------------------
# UserService.create_user
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserServiceCreate:
    """Tests for UserService.create_user()."""

    def test_create_user_returns_user_instance(self):
        user = UserService.create_user({
            "email": "new@example.com",
            "password": "Pass1!xyz",
            "first_name": "New",
            "last_name": "User",
        })
        assert isinstance(user, User)

    def test_create_user_stores_correct_email_and_name(self):
        user = UserService.create_user({
            "email": "new@example.com",
            "password": "Pass1!xyz",
            "first_name": "New",
            "last_name": "User",
        })
        assert user.email == "new@example.com"
        assert user.first_name == "New"
        assert user.last_name == "User"

    def test_create_user_password_is_hashed(self):
        user = UserService.create_user({
            "email": "new@example.com",
            "password": "Pass1!xyz",
            "first_name": "New",
            "last_name": "User",
        })
        assert user.check_password("Pass1!xyz")
        assert user.password != "Pass1!xyz"

    def test_create_user_with_role_assigns_it(self, admin_role):
        user = UserService.create_user({
            "email": "new@example.com",
            "password": "Pass1!xyz",
            "first_name": "New",
            "last_name": "User",
            "role_id": admin_role.pk,
        })
        assert user.role_id == admin_role.pk

    def test_create_user_without_role_has_no_role(self):
        user = UserService.create_user({
            "email": "new@example.com",
            "password": "Pass1!xyz",
            "first_name": "New",
            "last_name": "User",
        })
        assert user.role_id is None

    def test_create_user_is_active_by_default(self):
        user = UserService.create_user({
            "email": "new@example.com",
            "password": "Pass1!xyz",
            "first_name": "New",
            "last_name": "User",
        })
        assert user.is_active is True


# ---------------------------------------------------------------------------
# UserService.update_user
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserServiceUpdate:
    """Tests for UserService.update_user()."""

    def test_update_first_name_is_persisted(self, regular_user):
        updated = UserService.update_user(regular_user.pk, {"first_name": "Updated"})
        assert updated.first_name == "Updated"

    def test_update_last_name_is_persisted(self, regular_user):
        updated = UserService.update_user(regular_user.pk, {"last_name": "Surname"})
        assert updated.last_name == "Surname"

    def test_update_profile_phone_number_is_persisted(self, regular_user):
        updated = UserService.update_user(regular_user.pk, {"phone_number": "+12025550101"})
        assert updated.profile.phone_number == "+12025550101"

    def test_update_profile_address_is_persisted(self, regular_user):
        updated = UserService.update_user(regular_user.pk, {"address": "123 Main St"})
        assert updated.profile.address == "123 Main St"

    def test_update_user_and_profile_fields_together(self, regular_user):
        updated = UserService.update_user(
            regular_user.pk,
            {"first_name": "Alice", "phone_number": "+12025550101"},
        )
        assert updated.first_name == "Alice"
        assert updated.profile.phone_number == "+12025550101"

    def test_update_nonexistent_user_raises_not_found(self):
        with pytest.raises(UserNotFoundError):
            UserService.update_user(99999, {"first_name": "Ghost"})


# ---------------------------------------------------------------------------
# UserService.deactivate_user
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserServiceDeactivate:
    """Tests for UserService.deactivate_user()."""

    def test_deactivate_sets_is_active_to_false(self, regular_user):
        user = UserService.deactivate_user(regular_user.pk)
        assert user.is_active is False

    def test_deactivate_persists_to_database(self, regular_user):
        UserService.deactivate_user(regular_user.pk)
        user = User.objects.get(pk=regular_user.pk)
        assert user.is_active is False

    def test_deactivate_nonexistent_user_raises_not_found(self):
        with pytest.raises(UserNotFoundError):
            UserService.deactivate_user(99999)


# ---------------------------------------------------------------------------
# UserService.assign_role
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserServiceAssignRole:
    """Tests for UserService.assign_role()."""

    def test_assign_role_attaches_role_to_user(self, regular_user, staff_role):
        user = UserService.assign_role(regular_user.pk, staff_role.pk)
        assert user.role_id == staff_role.pk

    def test_assign_nonexistent_role_raises_not_found(self, regular_user):
        with pytest.raises(RoleNotFoundError):
            UserService.assign_role(regular_user.pk, 99999)

    def test_assign_role_to_nonexistent_user_raises_not_found(self, staff_role):
        with pytest.raises(UserNotFoundError):
            UserService.assign_role(99999, staff_role.pk)


# ---------------------------------------------------------------------------
# UserService.change_password
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserServiceChangePassword:
    """Tests for UserService.change_password()."""

    def test_change_password_succeeds_with_correct_old_password(self, regular_user):
        UserService.change_password(
            user_id=regular_user.pk,
            old_password="UserPass1!",
            new_password="NewPass2@",
        )
        regular_user.refresh_from_db()
        assert regular_user.check_password("NewPass2@")

    def test_change_password_wrong_old_password_raises_invalid_credentials(self, regular_user):
        with pytest.raises(InvalidCredentialsError):
            UserService.change_password(
                user_id=regular_user.pk,
                old_password="WrongOldPass!",
                new_password="NewPass2@",
            )

    def test_old_password_no_longer_works_after_change(self, regular_user):
        UserService.change_password(
            user_id=regular_user.pk,
            old_password="UserPass1!",
            new_password="NewPass2@",
        )
        regular_user.refresh_from_db()
        assert not regular_user.check_password("UserPass1!")


# ---------------------------------------------------------------------------
# RoleService
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestRoleService:
    """Tests for RoleService CRUD methods."""

    def test_create_role_returns_role_instance(self):
        role = RoleService.create_role({"name": "Manager", "description": "Team manager."})
        from accounts.models.role import Role
        assert isinstance(role, Role)
        assert role.pk is not None

    def test_update_role_changes_name(self, staff_role):
        updated = RoleService.update_role(staff_role.pk, {"name": "Senior Staff"})
        assert updated.name == "Senior Staff"

    def test_delete_role_without_users_succeeds(self, staff_role):
        role_pk = staff_role.pk
        RoleService.delete_role(role_pk)
        from accounts.models.role import Role
        assert not Role.objects.filter(pk=role_pk).exists()

    def test_delete_role_with_users_raises_validation_exception(self, admin_user, admin_role):
        """A role still assigned to users must not be deleted."""
        with pytest.raises(ValidationException):
            RoleService.delete_role(admin_role.pk)

    def test_delete_nonexistent_role_raises_not_found(self):
        with pytest.raises(RoleNotFoundError):
            RoleService.delete_role(99999)
