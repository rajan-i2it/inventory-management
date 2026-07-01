"""
Base exception classes for the application.

All domain exceptions should inherit from these base classes.
"""

from rest_framework.exceptions import APIException
from rest_framework import status


class BaseAppException(APIException):
    """
    Base exception for all custom application exceptions.

    Provides a consistent structure with status_code, detail, and error_code.
    """
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "An application error occurred."
    default_code = "application_error"

    def __init__(self, detail=None, code=None):
        super().__init__(detail=detail, code=code)


class ValidationException(BaseAppException):
    """
    Raised for business-level validation failures that aren't covered
    by DRF serializer validation (e.g. cross-model constraints).
    """
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "Validation failed."
    default_code = "validation_error"
