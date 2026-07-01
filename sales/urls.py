"""Sales application — top-level URL inclusion."""

from django.urls import path, include

app_name = "sales"

urlpatterns = [
    path("api/", include("sales.api.urls", namespace="sales-api")),
]
