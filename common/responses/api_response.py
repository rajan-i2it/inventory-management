"""
Standardised API response builders.

All API views should use these helpers to ensure a consistent response envelope:

Success:
{
    "success": true,
    "message": "...",
    "data": { ... }
}

Error:
{
    "success": false,
    "message": "...",
    "errors": { ... }
}
"""

from rest_framework.response import Response
from rest_framework import status


def success_response(data=None, message: str = "Success", http_status=status.HTTP_200_OK) -> Response:
    """
    Build a standardised success response.

    Args:
        data: Serialized data to include in the response.
        message: Human-readable success message.
        http_status: HTTP status code.

    Returns:
        DRF Response with standard envelope.
    """
    return Response(
        {
            "success": True,
            "message": message,
            "data": data,
        },
        status=http_status,
    )


def created_response(data=None, message: str = "Resource created successfully.") -> Response:
    """Build a 201 CREATED response."""
    return success_response(data=data, message=message, http_status=status.HTTP_201_CREATED)


def error_response(
    message: str = "An error occurred.",
    errors=None,
    http_status=status.HTTP_400_BAD_REQUEST,
) -> Response:
    """
    Build a standardised error response.

    Args:
        message: Human-readable error message.
        errors: Optional dict of field-level validation errors.
        http_status: HTTP status code.
    """
    return Response(
        {
            "success": False,
            "message": message,
            "errors": errors,
        },
        status=http_status,
    )
