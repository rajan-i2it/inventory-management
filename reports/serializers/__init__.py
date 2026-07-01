"""
Reports serializers package.

Provides filter (input) and report (output) serializers for every
report endpoint exposed by the reports application.
"""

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

__all__ = [
    "DailySalesFilterSerializer",
    "DailySalesReportSerializer",
    "MonthlySalesFilterSerializer",
    "MonthlySalesReportSerializer",
    "LowStockFilterSerializer",
    "LowStockProductSerializer",
    "TopSellingFilterSerializer",
    "TopSellingProductSerializer",
    "DashboardStatsSerializer",
    "ExportFilterSerializer",
]
