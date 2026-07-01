"""
Reports services package.

Each service class orchestrates one report type:
  - DailySalesService    — daily revenue and order aggregation
  - MonthlySalesService  — monthly revenue and order aggregation
  - LowStockService      — products below reorder threshold
  - TopSellingService    — products ranked by sales performance
  - DashboardService     — combined KPI statistics
  - ExportService        — file generation (CSV / Excel / PDF)
"""

from reports.services.daily_sales_service import DailySalesService
from reports.services.monthly_sales_service import MonthlySalesService
from reports.services.low_stock_service import LowStockService
from reports.services.top_selling_service import TopSellingService
from reports.services.dashboard_service import DashboardService
from reports.services.export_service import ExportService

__all__ = [
    "DailySalesService",
    "MonthlySalesService",
    "LowStockService",
    "TopSellingService",
    "DashboardService",
    "ExportService",
]
