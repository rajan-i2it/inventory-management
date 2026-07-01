"""Category domain exceptions."""

from rest_framework.exceptions import APIException
from rest_framework import status


class CategoryNotFoundError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Category not found."
    default_code = "category_not_found"
