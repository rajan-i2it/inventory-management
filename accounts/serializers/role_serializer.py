"""
Role serializers.

A single ModelSerializer covers both read (nested in user responses)
and write (create / update via role management endpoints).
"""

from rest_framework import serializers
from accounts.models.role import Role


class RoleSerializer(serializers.ModelSerializer):
    """
    Serializer for the Role model.

    Read:  id, name, description, created_at, updated_at
    Write: name (required, unique), description (optional)
    """

    class Meta:
        model = Role
        fields = ["id", "name", "description", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_name(self, value: str) -> str:
        """
        Reject a name that is already taken by a different role.
        Allows a role to be updated with its own existing name.
        """
        qs = Role.objects.filter(name__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A role with this name already exists.")
        return value
