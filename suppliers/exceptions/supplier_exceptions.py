"""Supplier domain exceptions."""

from rest_framework.exceptions import APIException
from rest_framework import status


class SupplierNotFoundError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Supplier not found."
    default_code = "supplier_not_found"


class SupplierAlreadyExistsError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "A supplier with this name or email already exists."
    default_code = "supplier_already_exists"


class ContactNotFoundError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Supplier contact not found."
    default_code = "contact_not_found"


class PurchaseOrderNotFoundError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Purchase order not found."
    default_code = "purchase_order_not_found"


class InvalidStatusTransitionError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "This status transition is not allowed."
    default_code = "invalid_status_transition"


class OrderNotEditableError(APIException):
    """Raised when trying to mutate an order that is no longer in DRAFT status."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Only orders in DRAFT status can be edited."
    default_code = "order_not_editable"
