"""
Accounts exceptions package.

Domain-specific exception classes for the accounts application.
"""

from accounts.exceptions.user_exceptions import (
    UserNotFoundError,
    UserAlreadyExistsError,
    UserDeactivatedError,
    RoleNotFoundError,
)
from accounts.exceptions.auth_exceptions import (
    InvalidCredentialsError,
    TokenExpiredError,
    TokenInvalidError,
)

__all__ = [
    "UserNotFoundError",
    "UserAlreadyExistsError",
    "UserDeactivatedError",
    "RoleNotFoundError",
    "InvalidCredentialsError",
    "TokenExpiredError",
    "TokenInvalidError",
]
