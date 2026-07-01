"""
Order status constants.

Single source of truth for SalesOrder status choices.
"""


class OrderStatus:
    """Sales order lifecycle statuses."""

    DRAFT = "DRAFT"
    CONFIRMED = "CONFIRMED"
    FULFILLED = "FULFILLED"
    CANCELLED = "CANCELLED"

    CHOICES = [
        (DRAFT, "Draft"),
        (CONFIRMED, "Confirmed"),
        (FULFILLED, "Fulfilled"),
        (CANCELLED, "Cancelled"),
    ]

    ALLOWED_TRANSITIONS = {
        DRAFT: [CONFIRMED, CANCELLED],
        CONFIRMED: [FULFILLED, CANCELLED],
        FULFILLED: [],
        CANCELLED: [],
    }
