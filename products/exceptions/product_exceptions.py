"""Product domain exceptions."""

from rest_framework.exceptions import APIException
from rest_framework import status


class ProductNotFoundError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Product not found."
    default_code = "product_not_found"


class ProductAlreadyExistsError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "A product with this SKU already exists."
    default_code = "product_already_exists"


class InsufficientStockError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Insufficient stock to complete this operation."
    default_code = "insufficient_stock"
