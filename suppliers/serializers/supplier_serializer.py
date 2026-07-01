"""
Supplier serializers.

SupplierListSerializer   — compact read (list endpoint)
SupplierDetailSerializer — full read with nested contacts (retrieve endpoint)
SupplierCreateSerializer — write input for supplier creation
SupplierUpdateSerializer — write input for partial supplier updates
"""

from rest_framework import serializers

from suppliers.models.supplier import Supplier
from suppliers.serializers.contact_serializer import SupplierContactSerializer


# ---------------------------------------------------------------------------
# Read serializers
# ---------------------------------------------------------------------------

class SupplierListSerializer(serializers.ModelSerializer):
    """
    Compact supplier representation for list responses.

    Avoids the overhead of nested contacts — shows only the key fields
    needed to identify and filter suppliers in a table view.
    """

    class Meta:
        model = Supplier
        fields = [
            "id",
            "name",
            "email",
            "phone",
            "is_active",
            "created_at",
        ]


class SupplierDetailSerializer(serializers.ModelSerializer):
    """
    Full supplier representation for retrieve responses.

    Includes all contacts (ordered primary-first by the model's Meta.ordering).
    """

    contacts = SupplierContactSerializer(many=True, read_only=True)

    class Meta:
        model = Supplier
        fields = [
            "id",
            "name",
            "email",
            "phone",
            "address",
            "website",
            "is_active",
            "contacts",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


# ---------------------------------------------------------------------------
# Write serializers
# ---------------------------------------------------------------------------

class SupplierCreateSerializer(serializers.Serializer):
    """
    Input for POST /suppliers/.

    Name is the only required field; all contact and address fields are
    optional so suppliers can be created quickly and fleshed out later.
    """

    name = serializers.CharField(max_length=200)
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")
    address = serializers.CharField(required=False, allow_blank=True, default="")
    website = serializers.URLField(max_length=255, required=False, allow_blank=True, default="")


class SupplierUpdateSerializer(serializers.Serializer):
    """
    Input for PATCH /suppliers/<pk>/.

    All fields are optional — only supplied fields are written.
    """

    name = serializers.CharField(max_length=200, required=False)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    website = serializers.URLField(max_length=255, required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)
