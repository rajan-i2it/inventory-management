"""
Standardised HTTP response messages.
"""


class HTTPMessages:
    """Human-readable messages for standard API responses."""

    CREATED = "Resource created successfully."
    UPDATED = "Resource updated successfully."
    DELETED = "Resource deleted successfully."
    RETRIEVED = "Resource retrieved successfully."
    OPERATION_SUCCESS = "Operation completed successfully."
    NOT_FOUND = "The requested resource was not found."
    PERMISSION_DENIED = "You do not have permission to perform this action."
    BAD_REQUEST = "The request contains invalid data."
    INTERNAL_ERROR = "An internal server error occurred."
