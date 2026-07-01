"""Suppliers application — top-level URL inclusion."""

from django.urls import path, include

app_name = "suppliers"

urlpatterns = [
    path("api/", include("suppliers.api.urls", namespace="suppliers-api")),
]
