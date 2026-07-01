"""
Common exceptions package.

Shared exception classes and the global exception handler for DRF.
"""

from common.exceptions.base_exceptions import BaseAppException, ValidationException
from common.exceptions.handlers import custom_exception_handler

__all__ = ["BaseAppException", "ValidationException", "custom_exception_handler"]
