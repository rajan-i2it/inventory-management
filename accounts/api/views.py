"""
Accounts API views.

Each view is a thin orchestrator:
  1. Validate input with a serializer (.is_valid(raise_exception=True))
  2. Delegate writes to a service, reads to a selector
  3. Return a standardised response via common.responses helpers

No business logic lives here.
"""

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated

from accounts.serializers.auth_serializer import (
    LoginSerializer,
    TokenRefreshSerializer,
    ChangePasswordSerializer,
)
from accounts.serializers.user_serializer import (
    UserListSerializer,
    UserDetailSerializer,
    UserCreateSerializer,
    UserUpdateSerializer,
)
from accounts.serializers.role_serializer import RoleSerializer
from accounts.services.auth_service import AuthService
from accounts.services.user_service import UserService
from accounts.services.role_service import RoleService
from accounts.selectors.user_selector import UserSelector
from accounts.selectors.role_selector import RoleSelector
from accounts.permissions.is_admin import IsAdminUser
from accounts.permissions.is_owner import IsOwnerOrAdmin
from common.responses.api_response import success_response, created_response
from common.pagination.standard_pagination import StandardResultsSetPagination
from common.schema.openapi_helpers import paginated_results, success_envelope


_TOKEN_PAIR = inline_serializer(
    name="TokenPair",
    fields={
        "access": serializers.CharField(),
        "refresh": serializers.CharField(),
    },
)


# ---------------------------------------------------------------------------
# Authentication views
# ---------------------------------------------------------------------------

class LoginView(APIView):
    """POST /api/v1/accounts/auth/login/"""

    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Auth"],
        request=LoginSerializer,
        responses={
            200: success_envelope(_TOKEN_PAIR, name="LoginResponse"),
        },
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens = AuthService.login(**serializer.validated_data)
        return success_response(data=tokens, message="Login successful.")


class LogoutView(APIView):
    """POST /api/v1/accounts/auth/logout/"""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Auth"],
        request=TokenRefreshSerializer,
        responses={
            200: success_envelope(
                serializers.JSONField(allow_null=True),
                name="LogoutResponse",
            ),
        },
    )
    def post(self, request):
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AuthService.logout(serializer.validated_data["refresh"])
        return success_response(message="Logged out successfully.")


class TokenRefreshView(APIView):
    """POST /api/v1/accounts/auth/token/refresh/"""

    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Auth"],
        request=TokenRefreshSerializer,
        responses={
            200: success_envelope(_TOKEN_PAIR, name="TokenRefreshResponse"),
        },
    )
    def post(self, request):
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens = AuthService.refresh_token(serializer.validated_data["refresh"])
        return success_response(data=tokens, message="Token refreshed successfully.")


# ---------------------------------------------------------------------------
# User management views
# ---------------------------------------------------------------------------

class UserListCreateView(APIView):
    """
    GET  /api/v1/accounts/users/  — Paginated list of all users (admin only)
    POST /api/v1/accounts/users/  — Create a new user            (admin only)
    """

    permission_classes = [IsAdminUser]

    @extend_schema(
        tags=["Users"],
        responses={
            200: success_envelope(
                paginated_results(UserListSerializer, name="UserListPaginated"),
                name="UserListResponse",
            ),
        },
    )
    def get(self, request):
        queryset = UserSelector.get_all_users()
        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = UserListSerializer(page, many=True)
        # Embed pagination metadata inside the standard success envelope.
        data = paginator.get_paginated_response(serializer.data).data
        return success_response(data=data, message="Users retrieved successfully.")

    @extend_schema(
        tags=["Users"],
        request=UserCreateSerializer,
        responses={
            201: success_envelope(UserDetailSerializer, name="UserCreateResponse"),
        },
    )
    def post(self, request):
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = UserService.create_user(serializer.validated_data)
        # Re-fetch with select_related so the response serializer has all data.
        user = UserSelector.get_user_by_id(user.pk)
        return created_response(
            data=UserDetailSerializer(user).data,
            message="User created successfully.",
        )


class UserRetrieveUpdateView(APIView):
    """
    GET   /api/v1/accounts/users/<pk>/  — Retrieve user details (owner or admin)
    PATCH /api/v1/accounts/users/<pk>/  — Partial update         (owner or admin)
    """

    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    @extend_schema(
        tags=["Users"],
        responses={
            200: success_envelope(UserDetailSerializer, name="UserDetailResponse"),
        },
    )
    def get(self, request, pk):
        user = UserSelector.get_user_by_id(pk)
        self.check_object_permissions(request, user)
        return success_response(
            data=UserDetailSerializer(user).data,
            message="User retrieved successfully.",
        )

    @extend_schema(
        tags=["Users"],
        request=UserUpdateSerializer,
        responses={
            200: success_envelope(UserDetailSerializer, name="UserUpdateResponse"),
        },
    )
    def patch(self, request, pk):
        user = UserSelector.get_user_by_id(pk)
        self.check_object_permissions(request, user)
        serializer = UserUpdateSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_user = UserService.update_user(user.pk, serializer.validated_data)
        return success_response(
            data=UserDetailSerializer(updated_user).data,
            message="User updated successfully.",
        )


class UserDeactivateView(APIView):
    """POST /api/v1/accounts/users/<pk>/deactivate/ — Soft-deactivate (admin only)"""

    permission_classes = [IsAdminUser]

    @extend_schema(
        tags=["Users"],
        responses={
            200: success_envelope(UserDetailSerializer, name="UserDeactivateResponse"),
        },
    )
    def post(self, request, pk):
        user = UserService.deactivate_user(pk)
        return success_response(
            data=UserDetailSerializer(user).data,
            message="User deactivated successfully.",
        )


class CurrentUserView(APIView):
    """GET /api/v1/accounts/users/me/ — Return the authenticated user's own profile"""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Users"],
        responses={
            200: success_envelope(UserDetailSerializer, name="CurrentUserResponse"),
        },
    )
    def get(self, request):
        # Use the selector so role and profile are pre-fetched in a single query.
        user = UserSelector.get_user_by_id(request.user.pk)
        return success_response(
            data=UserDetailSerializer(user).data,
            message="Profile retrieved successfully.",
        )


class ChangePasswordView(APIView):
    """POST /api/v1/accounts/users/me/change-password/"""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Users"],
        request=ChangePasswordSerializer,
        responses={
            200: success_envelope(
                serializers.JSONField(allow_null=True),
                name="ChangePasswordResponse",
            ),
        },
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        UserService.change_password(
            user_id=request.user.pk,
            old_password=serializer.validated_data["old_password"],
            new_password=serializer.validated_data["new_password"],
        )
        return success_response(message="Password changed successfully.")


# ---------------------------------------------------------------------------
# Role management views
# ---------------------------------------------------------------------------

class RoleListCreateView(APIView):
    """
    GET  /api/v1/accounts/roles/  — List all roles   (any authenticated user)
    POST /api/v1/accounts/roles/  — Create a new role (admin only)
    """

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminUser()]
        return [IsAuthenticated()]

    @extend_schema(
        tags=["Roles"],
        responses={
            200: success_envelope(
                RoleSerializer(many=True),
                name="RoleListResponse",
            ),
        },
    )
    def get(self, request):
        roles = RoleSelector.get_all_roles()
        serializer = RoleSerializer(roles, many=True)
        return success_response(data=serializer.data, message="Roles retrieved successfully.")

    @extend_schema(
        tags=["Roles"],
        request=RoleSerializer,
        responses={
            201: success_envelope(RoleSerializer, name="RoleCreateResponse"),
        },
    )
    def post(self, request):
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role = RoleService.create_role(serializer.validated_data)
        return created_response(
            data=RoleSerializer(role).data,
            message="Role created successfully.",
        )


class RoleRetrieveUpdateDestroyView(APIView):
    """
    GET    /api/v1/accounts/roles/<pk>/  — Retrieve role (any authenticated user)
    PATCH  /api/v1/accounts/roles/<pk>/  — Update role   (admin only)
    DELETE /api/v1/accounts/roles/<pk>/  — Delete role   (admin only)
    """

    def get_permissions(self):
        if self.request.method in ("PATCH", "DELETE"):
            return [IsAdminUser()]
        return [IsAuthenticated()]

    @extend_schema(
        tags=["Roles"],
        responses={
            200: success_envelope(RoleSerializer, name="RoleDetailResponse"),
        },
    )
    def get(self, request, pk):
        role = RoleSelector.get_role_by_id(pk)
        return success_response(
            data=RoleSerializer(role).data,
            message="Role retrieved successfully.",
        )

    @extend_schema(
        tags=["Roles"],
        request=RoleSerializer,
        responses={
            200: success_envelope(RoleSerializer, name="RoleUpdateResponse"),
        },
    )
    def patch(self, request, pk):
        role = RoleSelector.get_role_by_id(pk)
        serializer = RoleSerializer(role, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_role = RoleService.update_role(pk, serializer.validated_data)
        return success_response(
            data=RoleSerializer(updated_role).data,
            message="Role updated successfully.",
        )

    @extend_schema(
        tags=["Roles"],
        responses={204: None},
    )
    def delete(self, request, pk):
        RoleService.delete_role(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
