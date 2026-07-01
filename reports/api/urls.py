"""
Reports API URL routing.

All routes are mounted under /api/v1/reports/ from config/urls.py.

ViewSet wiring:
  ReportsViewSet.as_view({'get': '<action>'}) maps each URL to a single
  HTTP method, enforcing read-only access at the URL-dispatch level.
  Any non-GET request receives HTTP 405 Method Not Allowed automatically.

ExportReportView is kept as a standalone APIView because the export endpoint
requires a <str:report_type> URL path variable.
"""

from django.urls import path

from reports.api.views import ExportReportView, ReportsViewSet

app_name = "reports-api"

# Bind the ViewSet to individual URL entries.
# {'get': '<action_name>'} means only HTTP GET is accepted at each URL.
_reports = ReportsViewSet.as_view

urlpatterns = [
    # -----------------------------------------------------------------------
    # Sales reports
    # -----------------------------------------------------------------------
    path(
        "sales/daily/",
        _reports({"get": "daily_sales"}),
        name="daily-sales",
    ),
    path(
        "sales/monthly/",
        _reports({"get": "monthly_sales"}),
        name="monthly-sales",
    ),

    # -----------------------------------------------------------------------
    # Product / stock reports
    # -----------------------------------------------------------------------
    path(
        "products/low-stock/",
        _reports({"get": "low_stock"}),
        name="low-stock",
    ),
    path(
        "products/top-selling/",
        _reports({"get": "top_selling"}),
        name="top-selling",
    ),

    # -----------------------------------------------------------------------
    # Dashboard
    # -----------------------------------------------------------------------
    path(
        "dashboard/",
        _reports({"get": "dashboard"}),
        name="dashboard-stats",
    ),

    # -----------------------------------------------------------------------
    # Export  (?format=csv|excel|pdf)
    # report_type: daily-sales | monthly-sales | low-stock | top-selling
    # -----------------------------------------------------------------------
    path(
        "export/<str:report_type>/",
        ExportReportView.as_view(),
        name="export-report",
    ),
]
