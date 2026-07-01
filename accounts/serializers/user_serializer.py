"""
User serializers.

Four public serializers cover the full user lifecycle:
  UserListSerializer   — compact read (list endpoints)
  UserDetailSerializer — full read (retrieve endpoints, includes profile)
  UserCreateSerializer — write input for user creation
  UserUpdateSerializer — write input for partial user/profile updates
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from accounts.models.user import User
from accounts.models.profile import UserProfile
from accounts.serializers.role_serializer import RoleSerializer
from accounts.validators.password_validator import PasswordStrengthValidator
from accounts.validators.user_validator import UserValidator


# ---------------------------------------------------------------------------
# Internal: nested profile output
# ---------------------------------------------------------------------------

class _UserProfileOutputSerializer(serializers.ModelSerializer):
    """Read-only profile data embedded inside UserDetailSerializer."""

    class Meta:
        model = UserProfile
        fields = ["phone_number", "avatar", "address"]


# ---------------------------------------------------------------------------
# Read serializers
# ---------------------------------------------------------------------------

class UserListSerializer(serializers.ModelSerializer):
    """
    Compact user representation for list responses.

    Returns enough information for a user table/list without the overhead
    of the full profile.
    """

    role = RoleSerializer(read_only=True)
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "is_active",
            "role",
            "date_joined",
        ]


class UserDetailSerializer(UserListSerializer):
    """
    Full user representation for retrieve responses.

    Extends UserListSerializer with profile data and updated_at timestamp.
    Profile is always present (created automatically via signal on User save).
    """

    profile = _UserProfileOutputSerializer(read_only=True)

    class Meta(UserListSerializer.Meta):
        fields = UserListSerializer.Meta.fields + ["updated_at", "profile"]


# ---------------------------------------------------------------------------
# Write serializers
# ---------------------------------------------------------------------------

class UserCreateSerializer(serializers.Serializer):
    """
    Input for POST /users/.

    Password is hashed inside UserService.create_user() — never stored raw.
    role_id is optional; a user can be created without a role.
    """

    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    role_id = serializers.IntegerField(required=False, allow_null=True)

    def validate_email(self, value: str) -> str:
        """Reject emails already registered in the system."""
        UserValidator.validate_email_unique(value)
        return value.lower()

    def validate_password(self, value: str) -> str:
        """Enforce password complexity rules."""
        try:
            PasswordStrengthValidator().validate(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return value

    def validate_role_id(self, value: int) -> int:
        """Verify the role exists before assigning it."""
        if value is not None:
            from accounts.selectors.role_selector import RoleSelector
            from accounts.exceptions.user_exceptions import RoleNotFoundError
            try:
                RoleSelector.get_role_by_id(value)
            except RoleNotFoundError:
                raise serializers.ValidationError("Role not found.")
        return value

    def create(self, validated_data: dict) -> User:
        from accounts.services.user_service import UserService
        return UserService.create_user(validated_data)


class UserUpdateSerializer(serializers.Serializer):
    """
    Input for PATCH /users/<pk>/.

    All fields are optional — only provided fields are updated.
    User fields (first_name, last_name) and profile fields (phone_number,
    avatar, address) are accepted together; UserService splits them.
    """

    first_name = serializers.CharField(max_length=150, required=False)
    last_name = serializers.CharField(max_length=150, required=False)
    phone_number = serializers.CharField(max_length=20, required=False, allow_blank=True)
    avatar = serializers.ImageField(required=False, allow_null=True)
    address = serializers.CharField(required=False, allow_blank=True)

    def update(self, instance: User, validated_data: dict) -> User:
        from accounts.services.user_service import UserService
        return UserService.update_user(instance.pk, validated_data)
