"""
Shared validation functions.

These can be used as Django validator callables or called directly from serializers.
"""

import re
from django.core.exceptions import ValidationError


def validate_positive_number(value):
    """
    Validate that the value is a positive number (> 0).

    Raises:
        ValidationError: If value is not positive.
    """
    if value <= 0:
        raise ValidationError(f"{value} must be a positive number.")


def validate_phone_number(value: str):
    """
    Validate international phone number format.

    Accepts formats: +1234567890, 1234567890 (7–15 digits).

    TODO: Implement with E.164 format regex.
    """
    pattern = re.compile(r"^\+?[1-9]\d{6,14}$")
    if not pattern.match(str(value)):
        raise ValidationError(f"'{value}' is not a valid phone number.")
