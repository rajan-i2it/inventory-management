"""
Supplier contact serializers.

SupplierContactSerializer      — read (nested inside SupplierDetailSerializer)
SupplierContactWriteSerializer — write input (add/update contact endpoints)
"""

from rest_framework import serializers

from suppliers.models.contact import SupplierContact


class SupplierContactSerializer(serializers.ModelSerializer):
    """
    Read serializer for SupplierContact.

    full_name is a computed property on the model; exposed here so
    consumers have a single display-ready field alongside the raw parts.
    """

    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = SupplierContact
        fields = [
            "id",
            "first_name",
            "last_name",
            "full_name",
            "email",
            "phone",
            "is_primary",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "full_name", "created_at", "updated_at"]


class SupplierContactWriteSerializer(serializers.Serializer):
    """
    Write input for contact create and update endpoints.

    All fields except first_name / last_name are optional to allow
    partial updates from the set-primary-contact flow.
    """

    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")
    is_primary = serializers.BooleanField(required=False, default=False)
