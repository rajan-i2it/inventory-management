"""Products application — top-level URL inclusion."""

from django.urls import path, include

app_name = "products"

urlpatterns = [
    path("api/", include("products.api.urls", namespace="products-api")),
]
