"""
Product-specific validators.

Called from serializers before data reaches the service layer.
"""

import re

from rest_framework import serializers

from products.exceptions.product_exceptions import ProductAlreadyExistsError

# SKU must be 1–50 characters: uppercase/lowercase letters, digits, and hyphens only.
_SKU_PATTERN = re.compile(r"^[A-Za-z0-9\-]{1,50}$")


class ProductValidator:
    """Validation helpers for product domain data."""

    @staticmethod
    def validate_sku_format(sku: str) -> None:
        """
        Raise serializers.ValidationError if the SKU does not match the
        expected format: 1–50 alphanumeric characters and hyphens.

        Args:
            sku: The SKU string to validate.
        """
        if not _SKU_PATTERN.match(sku):
            raise serializers.ValidationError(
                "SKU must be 1–50 characters and contain only letters, digits, and hyphens."
            )

    @staticmethod
    def validate_sku_unique(sku: str, exclude_product_id: int = None) -> None:
        """
        Raise ProductAlreadyExistsError if the SKU is already taken.

        Args:
            sku:                The SKU to check (case-insensitive).
            exclude_product_id: PK of the product being updated; its own SKU
                                is excluded from the uniqueness check.
        """
        from products.selectors.product_selector import ProductSelector

        if ProductSelector.sku_exists(sku, exclude_id=exclude_product_id):
            raise ProductAlreadyExistsError()
