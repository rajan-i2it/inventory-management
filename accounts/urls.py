"""
Accounts application — top-level URL inclusion.

Delegates all routing to the API layer.
"""

from django.urls import path, include

app_name = "accounts"

urlpatterns = [
    path("api/", include("accounts.api.urls", namespace="accounts-api")),
]
