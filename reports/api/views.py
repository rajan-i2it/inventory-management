"""
Reports API views.

Architecture:
  - ReportsViewSet  — a single read-only ViewSet for all five report actions.
                      Mapped to GET-only URL entries in api/urls.py so only
                      HTTP GET is reachable for every action.
  - ExportReportView — kept as a standalone APIView because the export endpoint
                       requires a URL path variable (<str:report_type>) that does
                       not map cleanly inside a ViewSet.

Design rules (same as the rest of the project):
  - No business logic in views.
  - No direct ORM access in views.
  - Validate input → call service → return response.
"""

from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from reports.serializers.daily_sales_serializer import (
    DailySalesFilterSerializer,
    DailySalesReportSerializer,
)
from reports.serializers.monthly_sales_serializer import (
    MonthlySalesFilterSerializer,
    MonthlySalesReportSerializer,
)
from reports.serializers.low_stock_serializer import (
    LowStockFilterSerializer,
    LowStockProductSerializer,
)
from reports.serializers.top_selling_serializer import (
    TopSellingFilterSerializer,
    TopSellingProductSerializer,
)
from reports.serializers.dashboard_serializer import DashboardStatsSerializer
from reports.serializers.export_serializer import ExportFilterSerializer
from reports.services.daily_sales_service import DailySalesService
from reports.services.monthly_sales_service import MonthlySalesService
from reports.services.low_stock_service import LowStockService
from reports.services.top_selling_service import TopSellingService
from reports.services.dashboard_service import DashboardService
from reports.services.export_service import ExportService
from reports.permissions.report_permissions import IsReportViewer
from common.responses.api_response import success_response
from common.pagination.standard_pagination import StandardResultsSetPagination
from common.schema.openapi_helpers import paginated_results, success_envelope


class ReportsViewSet(viewsets.ViewSet):
    """
    Read-only ViewSet for all reporting endpoints.

    A single permission_classes declaration covers every action.
    Each action is wired to GET-only in api/urls.py, so non-GET
    requests receive HTTP 405 at the framework level automatically.

    URL mapping (defined in api/urls.py):
        GET sales/daily/           → daily_sales
        GET sales/monthly/         → monthly_sales
        GET products/low-stock/    → low_stock
        GET products/top-selling/  → top_selling
        GET dashboard/             → dashboard
    """

    permission_classes = [IsAuthenticated, IsReportViewer]

    # -----------------------------------------------------------------------
    # Sales reports
    # -----------------------------------------------------------------------

    @extend_schema(
        tags=["Reports - Sales"],
        summary="Daily sales report",
        description=(
            "Returns a paginated daily breakdown of sales. "
            "Defaults to the last 30 days when no date filter is supplied."
        ),
        parameters=[DailySalesFilterSerializer],
        responses={
            200: success_envelope(
                paginated_results(DailySalesReportSerializer, name="DailySalesPaginated"),
                name="DailySalesResponse",
            ),
        },
    )
    def daily_sales(self, request):
        """GET /api/v1/reports/sales/daily/"""
        filter_serializer = DailySalesFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)

        report_data = DailySalesService.get_daily_sales_report(
            filters=filter_serializer.validated_data,
        )

        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(report_data, request)
        serializer = DailySalesReportSerializer(page, many=True)
        data = paginator.get_paginated_response(serializer.data).data

        return success_response(data=data, message="Daily sales report retrieved successfully.")

    @extend_schema(
        tags=["Reports - Sales"],
        summary="Monthly sales report",
        description=(
            "Returns a paginated monthly breakdown of sales. "
            "Defaults to the current calendar year when no year filter is supplied."
        ),
        parameters=[MonthlySalesFilterSerializer],
        responses={
            200: success_envelope(
                paginated_results(MonthlySalesReportSerializer, name="MonthlySalesPaginated"),
                name="MonthlySalesResponse",
            ),
        },
    )
    def monthly_sales(self, request):
        """GET /api/v1/reports/sales/monthly/"""
        filter_serializer = MonthlySalesFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)

        report_data = MonthlySalesService.get_monthly_sales_report(
            filters=filter_serializer.validated_data,
        )

        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(report_data, request)
        serializer = MonthlySalesReportSerializer(page, many=True)
        data = paginator.get_paginated_response(serializer.data).data

        return success_response(data=data, message="Monthly sales report retrieved successfully.")

    # -----------------------------------------------------------------------
    # Product / stock reports
    # -----------------------------------------------------------------------

    @extend_schema(
        tags=["Reports - Products"],
        summary="Low stock products report",
        description=(
            "Returns a paginated list of active products at or below their "
            "stock threshold, ordered by deficit (most critical first)."
        ),
        parameters=[LowStockFilterSerializer],
        responses={
            200: success_envelope(
                paginated_results(LowStockProductSerializer, name="LowStockPaginated"),
                name="LowStockResponse",
            ),
        },
    )
    def low_stock(self, request):
        """GET /api/v1/reports/products/low-stock/"""
        filter_serializer = LowStockFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)

        report_data = LowStockService.get_low_stock_report(
            filters=filter_serializer.validated_data,
        )

        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(report_data, request)
        serializer = LowStockProductSerializer(page, many=True)
        data = paginator.get_paginated_response(serializer.data).data

        return success_response(data=data, message="Low stock report retrieved successfully.")

    @extend_schema(
        tags=["Reports - Products"],
        summary="Top selling products report",
        description=(
            "Returns active products ranked by revenue or units sold. "
            "Defaults to the current calendar month when no date window is supplied."
        ),
        parameters=[TopSellingFilterSerializer],
        responses={
            200: success_envelope(
                paginated_results(TopSellingProductSerializer, name="TopSellingPaginated"),
                name="TopSellingResponse",
            ),
        },
    )
    def top_selling(self, request):
        """GET /api/v1/reports/products/top-selling/"""
        filter_serializer = TopSellingFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)

        report_data = TopSellingService.get_top_selling_products(
            filters=filter_serializer.validated_data,
        )

        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(report_data, request)
        serializer = TopSellingProductSerializer(page, many=True)
        data = paginator.get_paginated_response(serializer.data).data

        return success_response(data=data, message="Top selling products retrieved successfully.")

    # -----------------------------------------------------------------------
    # Dashboard
    # -----------------------------------------------------------------------

    @extend_schema(
        tags=["Reports - Dashboard"],
        summary="Dashboard KPI statistics",
        description=(
            "Returns a single object of high-level KPIs: all-time and current-month "
            "revenue, order counts, stock alerts, and top 5 products this month."
        ),
        responses={
            200: success_envelope(DashboardStatsSerializer, name="DashboardStatsResponse"),
        },
    )
    def dashboard(self, request):
        """GET /api/v1/reports/dashboard/"""
        stats = DashboardService.get_dashboard_stats()
        serializer = DashboardStatsSerializer(stats)
        return success_response(
            data=serializer.data,
            message="Dashboard statistics retrieved successfully.",
        )


# ---------------------------------------------------------------------------
# Export — standalone view (needs <str:report_type> URL path variable)
# ---------------------------------------------------------------------------

class ExportReportView(APIView):
    """
    GET /api/v1/reports/export/<report_type>/

    Export any report as a downloadable file.

    Path parameters:
        report_type (str): "daily-sales" | "monthly-sales"
                           | "low-stock"  | "top-selling"

    Query parameters:
        format    (str):  "csv" (default) | "excel" | "pdf"
        date_from (date): Inclusive filter start date.
        date_to   (date): Inclusive filter end date.

    Returns an HttpResponse with Content-Type and Content-Disposition headers
    set for a browser file download — NOT wrapped in the standard JSON envelope.
    """

    permission_classes = [IsAuthenticated, IsReportViewer]
    # Enforce read-only at the class level — no write methods exist.
    http_method_names = ["get", "head", "options"]

    @extend_schema(
        tags=["Reports - Export"],
        summary="Export a report",
        description=(
            "Downloads a report in the requested format. "
            "Returns a raw file response (not a JSON envelope)."
        ),
        parameters=[ExportFilterSerializer],
        responses={200: None},
    )
    def get(self, request, report_type: str):
        filter_serializer = ExportFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)

        return ExportService.export_report(
            report_type=report_type,
            filters=filter_serializer.validated_data,
        )
