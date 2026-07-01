"""
Reports application — top-level URL inclusion.

Delegates all routing to the API layer.
Mount this in config/urls.py under api_v1_urlpatterns:
    path("reports/", include("reports.api.urls", namespace="reports-api")),
"""

from django.urls import path, include

app_name = "reports"

urlpatterns = [
    path("api/", include("reports.api.urls", namespace="reports-api")),
]
