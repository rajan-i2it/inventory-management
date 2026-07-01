"""
Authentication domain exceptions.
"""

from rest_framework.exceptions import APIException
from rest_framework import status


class InvalidCredentialsError(APIException):
    """Raised when login credentials are invalid."""
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "Invalid email or password."
    default_code = "invalid_credentials"


class TokenExpiredError(APIException):
    """Raised when a JWT token has expired."""
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "Token has expired."
    default_code = "token_expired"


class TokenInvalidError(APIException):
    """Raised when a JWT token is malformed or invalid."""
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "Token is invalid."
    default_code = "token_invalid"
