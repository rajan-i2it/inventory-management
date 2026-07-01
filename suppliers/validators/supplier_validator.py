"""Supplier-specific validators."""


class SupplierValidator:
    """
    Validators for supplier data.

    TODO:
    - Validate supplier name uniqueness
    - Validate phone number format
    - Validate website URL format
    """

    @staticmethod
    def validate_name_unique(name: str, exclude_supplier_id: int = None):
        """Validate supplier name uniqueness. TODO: Implement."""
        raise NotImplementedError
