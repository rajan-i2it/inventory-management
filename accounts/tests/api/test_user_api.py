"""
API tests for user and role management endpoints.

Covers permission enforcement, response shape, and key business rules
for every user/role endpoint.
"""

import pytest
from rest_framework import status

USERS_URL = "/api/v1/accounts/users/"
ME_URL = "/api/v1/accounts/users/me/"
CHANGE_PASSWORD_URL = "/api/v1/accounts/users/me/change-password/"
ROLES_URL = "/api/v1/accounts/roles/"


def user_url(pk): return f"/api/v1/accounts/users/{pk}/"
def deactivate_url(pk): return f"/api/v1/accounts/users/{pk}/deactivate/"
def role_url(pk): return f"/api/v1/accounts/roles/{pk}/"


# ---------------------------------------------------------------------------
# User list / create
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserListAPI:
    """Tests for GET /api/v1/accounts/users/"""

    def test_admin_can_list_users(self, admin_api_client, regular_user):
        response = admin_api_client.get(USERS_URL)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_list_response_is_paginated(self, admin_api_client, regular_user):
        response = admin_api_client.get(USERS_URL)
        data = response.data["data"]
        assert "count" in data
        assert "results" in data
        assert isinstance(data["results"], list)

    def test_non_admin_cannot_list_users(self, regular_api_client):
        response = regular_api_client.get(USERS_URL)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_cannot_list_users(self, api_client):
        response = api_client.get(USERS_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestUserCreateAPI:
    """Tests for POST /api/v1/accounts/users/"""

    VALID_PAYLOAD = {
        "email": "newuser@example.com",
        "password": "NewPass1!",
        "first_name": "New",
        "last_name": "User",
    }

    def test_admin_can_create_user(self, admin_api_client):
        response = admin_api_client.post(USERS_URL, self.VALID_PAYLOAD)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["success"] is True

    def test_created_user_data_is_returned_in_response(self, admin_api_client):
        response = admin_api_client.post(USERS_URL, self.VALID_PAYLOAD)
        assert response.data["data"]["email"] == "newuser@example.com"
        assert response.data["data"]["first_name"] == "New"

    def test_non_admin_cannot_create_user(self, regular_api_client):
        response = regular_api_client.post(USERS_URL, self.VALID_PAYLOAD)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_weak_password_returns_400(self, admin_api_client):
        response = admin_api_client.post(USERS_URL, {**self.VALID_PAYLOAD, "password": "weak"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data["success"] is False

    def test_duplicate_email_returns_409(self, admin_api_client, regular_user):
        response = admin_api_client.post(USERS_URL, {**self.VALID_PAYLOAD, "email": "user@example.com"})
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_missing_required_fields_returns_400(self, admin_api_client):
        response = admin_api_client.post(USERS_URL, {"email": "x@example.com"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_invalid_role_id_returns_400(self, admin_api_client):
        response = admin_api_client.post(USERS_URL, {**self.VALID_PAYLOAD, "role_id": 99999})
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ---------------------------------------------------------------------------
# User retrieve / update
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserRetrieveAPI:
    """Tests for GET /api/v1/accounts/users/<pk>/"""

    def test_user_can_retrieve_own_profile(self, regular_api_client, regular_user):
        response = regular_api_client.get(user_url(regular_user.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["email"] == "user@example.com"

    def test_admin_can_retrieve_any_user(self, admin_api_client, regular_user):
        response = admin_api_client.get(user_url(regular_user.pk))
        assert response.status_code == status.HTTP_200_OK

    def test_non_admin_cannot_retrieve_other_user(self, regular_api_client, admin_user):
        response = regular_api_client.get(user_url(admin_user.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_returns_401(self, api_client, regular_user):
        response = api_client.get(user_url(regular_user.pk))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_nonexistent_user_returns_404(self, admin_api_client):
        response = admin_api_client.get(user_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_response_includes_profile_data(self, regular_api_client, regular_user):
        response = regular_api_client.get(user_url(regular_user.pk))
        assert "profile" in response.data["data"]


@pytest.mark.django_db
class TestUserUpdateAPI:
    """Tests for PATCH /api/v1/accounts/users/<pk>/"""

    def test_user_can_update_own_name(self, regular_api_client, regular_user):
        response = regular_api_client.patch(user_url(regular_user.pk), {"first_name": "Updated"})
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["first_name"] == "Updated"

    def test_user_can_update_own_profile_fields(self, regular_api_client, regular_user):
        response = regular_api_client.patch(
            user_url(regular_user.pk), {"phone_number": "+12025550101"}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["profile"]["phone_number"] == "+12025550101"

    def test_admin_can_update_any_user(self, admin_api_client, regular_user):
        response = admin_api_client.patch(user_url(regular_user.pk), {"last_name": "Patched"})
        assert response.status_code == status.HTTP_200_OK

    def test_non_admin_cannot_update_other_user(self, regular_api_client, admin_user):
        response = regular_api_client.patch(user_url(admin_user.pk), {"first_name": "Hacked"})
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ---------------------------------------------------------------------------
# Current user (me)
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCurrentUserAPI:
    """Tests for GET /api/v1/accounts/users/me/"""

    def test_returns_authenticated_user_data(self, regular_api_client, regular_user):
        response = regular_api_client.get(ME_URL)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["email"] == "user@example.com"

    def test_unauthenticated_returns_401(self, api_client):
        response = api_client.get(ME_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ---------------------------------------------------------------------------
# Change password
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestChangePasswordAPI:
    """Tests for POST /api/v1/accounts/users/me/change-password/"""

    def test_valid_change_returns_200(self, regular_api_client):
        response = regular_api_client.post(CHANGE_PASSWORD_URL, {
            "old_password": "UserPass1!",
            "new_password": "NewSecure2@",
            "confirm_password": "NewSecure2@",
        })
        assert response.status_code == status.HTTP_200_OK

    def test_wrong_old_password_returns_401(self, regular_api_client):
        response = regular_api_client.post(CHANGE_PASSWORD_URL, {
            "old_password": "WrongOld1!",
            "new_password": "NewSecure2@",
            "confirm_password": "NewSecure2@",
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_mismatched_new_passwords_return_400(self, regular_api_client):
        response = regular_api_client.post(CHANGE_PASSWORD_URL, {
            "old_password": "UserPass1!",
            "new_password": "NewSecure2@",
            "confirm_password": "Different2@",
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_weak_new_password_returns_400(self, regular_api_client):
        response = regular_api_client.post(CHANGE_PASSWORD_URL, {
            "old_password": "UserPass1!",
            "new_password": "weak",
            "confirm_password": "weak",
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_unauthenticated_returns_401(self, api_client):
        response = api_client.post(CHANGE_PASSWORD_URL, {
            "old_password": "UserPass1!",
            "new_password": "NewSecure2@",
            "confirm_password": "NewSecure2@",
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ---------------------------------------------------------------------------
# Deactivate user
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestUserDeactivateAPI:
    """Tests for POST /api/v1/accounts/users/<pk>/deactivate/"""

    def test_admin_can_deactivate_user(self, admin_api_client, regular_user):
        response = admin_api_client.post(deactivate_url(regular_user.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["is_active"] is False

    def test_non_admin_cannot_deactivate_user(self, regular_api_client, admin_user):
        response = regular_api_client.post(deactivate_url(admin_user.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_deactivate_nonexistent_user_returns_404(self, admin_api_client):
        response = admin_api_client.post(deactivate_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND


# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestRoleListAPI:
    """Tests for GET /api/v1/accounts/roles/"""

    def test_authenticated_user_can_list_roles(self, regular_api_client, staff_role):
        response = regular_api_client.get(ROLES_URL)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_unauthenticated_cannot_list_roles(self, api_client):
        response = api_client.get(ROLES_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestRoleCreateAPI:
    """Tests for POST /api/v1/accounts/roles/"""

    def test_admin_can_create_role(self, admin_api_client):
        response = admin_api_client.post(ROLES_URL, {"name": "Auditor", "description": ""})
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["data"]["name"] == "Auditor"

    def test_non_admin_cannot_create_role(self, regular_api_client):
        response = regular_api_client.post(ROLES_URL, {"name": "Auditor"})
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_duplicate_role_name_returns_400(self, admin_api_client, staff_role):
        response = admin_api_client.post(ROLES_URL, {"name": "Staff"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestRoleDetailAPI:
    """Tests for GET/PATCH/DELETE /api/v1/accounts/roles/<pk>/"""

    def test_authenticated_user_can_retrieve_role(self, regular_api_client, staff_role):
        response = regular_api_client.get(role_url(staff_role.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["name"] == "Staff"

    def test_admin_can_update_role(self, admin_api_client, staff_role):
        response = admin_api_client.patch(role_url(staff_role.pk), {"name": "Senior Staff"})
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["name"] == "Senior Staff"

    def test_non_admin_cannot_update_role(self, regular_api_client, staff_role):
        response = regular_api_client.patch(role_url(staff_role.pk), {"name": "Renamed"})
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_can_delete_role_without_users(self, admin_api_client, staff_role):
        response = admin_api_client.delete(role_url(staff_role.pk))
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_delete_role_assigned_to_users_returns_422(self, admin_api_client, admin_user, admin_role):
        response = admin_api_client.delete(role_url(admin_role.pk))
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_retrieve_nonexistent_role_returns_404(self, regular_api_client):
        response = regular_api_client.get(role_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND
