"""
Reports selectors package.

Read-only data retrieval layer for the reports application.
All ORM access is delegated from here down to the custom QuerySet classes
in reports.selectors.querysets.

Selector classes:
  SalesReportSelector  — daily and monthly sales aggregations
  StockReportSelector  — low stock and top selling product queries
  DashboardSelector    — pre-computed KPI summaries for the dashboard

Custom QuerySet classes (lowest ORM layer):
  SalesReportQuerySet  — group-by and aggregation over sales models
  StockReportQuerySet  — annotation and ranking over product / inventory models
"""

from reports.selectors.sales_report_selector import SalesReportSelector
from reports.selectors.stock_report_selector import StockReportSelector
from reports.selectors.dashboard_selector import DashboardSelector

__all__ = [
    "SalesReportSelector",
    "StockReportSelector",
    "DashboardSelector",
]
