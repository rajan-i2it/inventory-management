"""Sales order validators."""


class SalesOrderValidator:
    """
    Validators for sales order data.

    TODO:
    - Validate order has at least one item
    - Validate all order items reference active products
    - Validate quantity is positive for each item
    - Validate status transitions are allowed
    """

    @staticmethod
    def validate_has_items(order_items: list):
        """Validate order has at least one item. TODO: Implement."""
        raise NotImplementedError

    @staticmethod
    def validate_status_transition(current_status: str, new_status: str):
        """
        Validate that the status transition is allowed.

        Allowed transitions:
        DRAFT → CONFIRMED
        CONFIRMED → FULFILLED
        DRAFT | CONFIRMED → CANCELLED

        TODO: Implement.
        """
        raise NotImplementedError
