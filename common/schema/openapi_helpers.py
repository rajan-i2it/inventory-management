"""
OpenAPI schema helpers for drf-spectacular documentation.

The API uses a custom success envelope ({success, message, data}).
These helpers document that shape in Swagger UI for plain APIView endpoints.
"""

from drf_spectacular.utils import inline_serializer
from rest_framework import serializers


def success_envelope(data_field, *, name: str):
    """Build an inline serializer matching the standard success response envelope."""
    return inline_serializer(
        name=name,
        fields={
            "success": serializers.BooleanField(default=True),
            "message": serializers.CharField(),
            "data": data_field,
        },
    )


def paginated_results(item_serializer, *, name: str):
    """Build an inline serializer for StandardResultsSetPagination data."""
    return inline_serializer(
        name=name,
        fields={
            "count": serializers.IntegerField(),
            "next": serializers.URLField(allow_null=True, required=False),
            "previous": serializers.URLField(allow_null=True, required=False),
            "page_size": serializers.IntegerField(),
            "results": item_serializer(many=True),
        },
    )
