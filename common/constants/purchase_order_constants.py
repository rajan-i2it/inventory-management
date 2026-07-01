"""
Purchase order status constants.

Single source of truth for PurchaseOrder status choices and the
allowed lifecycle transitions between them.
"""


class PurchaseOrderStatus:
    """Purchase order lifecycle statuses."""

    DRAFT = "DRAFT"
    SENT = "SENT"
    RECEIVED = "RECEIVED"
    CANCELLED = "CANCELLED"

    CHOICES = [
        (DRAFT, "Draft"),
        (SENT, "Sent"),
        (RECEIVED, "Received"),
        (CANCELLED, "Cancelled"),
    ]

    # Keys are the current status; values are the statuses it may move to.
    ALLOWED_TRANSITIONS = {
        DRAFT: [SENT, CANCELLED],
        SENT: [RECEIVED, CANCELLED],
        RECEIVED: [],
        CANCELLED: [],
    }
