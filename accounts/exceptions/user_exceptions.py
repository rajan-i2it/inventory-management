"""
User domain exceptions.
"""

from rest_framework.exceptions import APIException
from rest_framework import status


class UserNotFoundError(APIException):
    """Raised when a requested user does not exist."""
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "User not found."
    default_code = "user_not_found"


class UserAlreadyExistsError(APIException):
    """Raised when attempting to register an already-registered email."""
    status_code = status.HTTP_409_CONFLICT
    default_detail = "A user with this email already exists."
    default_code = "user_already_exists"


class UserDeactivatedError(APIException):
    """Raised when a deactivated user attempts to authenticate."""
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "This account has been deactivated."
    default_code = "user_deactivated"


class RoleNotFoundError(APIException):
    """Raised when a requested role does not exist."""
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Role not found."
    default_code = "role_not_found"
