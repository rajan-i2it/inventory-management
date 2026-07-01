"""Sales order domain exceptions."""

from rest_framework.exceptions import APIException
from rest_framework import status


class OrderNotFoundError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Sales order not found."
    default_code = "order_not_found"


class InvalidOrderStatusTransitionError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "This status transition is not allowed."
    default_code = "invalid_status_transition"


class OrderAlreadyCancelledError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "This order has already been cancelled."
    default_code = "order_already_cancelled"


class OrderAlreadyFulfilledError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "This order has already been fulfilled."
    default_code = "order_already_fulfilled"
