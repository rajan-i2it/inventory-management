"""
Custom DRF exception handler.

Wraps all exceptions in a consistent API response envelope:

{
    "success": false,
    "message": "Human-readable error message",
    "errors": { ... }  // present only for validation errors
}

Registered in settings via REST_FRAMEWORK["EXCEPTION_HANDLER"].
"""

import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Normalise all DRF exception responses into a single envelope shape.

    Three cases handled:
    1. DRF APIException subclass with a "detail" key → message from detail, no errors dict.
    2. DRF serializer ValidationError → field-level errors dict, generic message.
    3. Unhandled exception (response is None) → 500 with generic message.
    """
    response = exception_handler(exc, context)

    if response is None:
        logger.error(
            "Unhandled exception in %s: %s",
            context.get("view"),
            exc,
            exc_info=True,
        )
        return Response(
            {
                "success": False,
                "message": "An unexpected error occurred.",
                "errors": None,
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    data = response.data

    if isinstance(data, dict) and "detail" in data:
        # Standard DRF exception: AuthenticationFailed, PermissionDenied, NotFound, etc.
        message = str(data["detail"])
        errors = None
    elif isinstance(data, dict):
        # Serializer validation errors: {"field": ["msg", ...], ...}
        message = "Validation failed."
        errors = data
    elif isinstance(data, list):
        # Non-field serializer errors returned as a list
        message = "Validation failed."
        errors = {"non_field_errors": data}
    else:
        message = "An error occurred."
        errors = None

    if response.status_code >= 500:
        logger.error("Server error [%s]: %s", response.status_code, exc, exc_info=True)

    response.data = {
        "success": False,
        "message": message,
        "errors": errors,
    }
    return response
