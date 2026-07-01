"""
Dashboard selector.

Read-only data retrieval specifically for the management dashboard KPIs.
Each method issues a single, targeted query — never loads full model instances.

All date arithmetic uses ``django.utils.timezone.localdate()`` so that the
"current month" boundary respects the project's configured TIME_ZONE.
"""

from __future__ import annotations

import datetime
from typing import Any


class DashboardSelector:
    """Read-only query helpers for dashboard KPI data."""

    @staticmethod
    def get_all_time_revenue_summary() -> dict[str, Any]:
        """
        Return total revenue and total order count across all time.

        Delegates to ``SalesReportSelector.get_revenue_summary`` with no date
        bounds, so the aggregate covers every CONFIRMED / FULFILLED order.

        Returns:
            ``{"total_revenue": Decimal, "total_orders": int}``
            Both keys are always present with safe zero defaults.
        """
        from reports.selectors.sales_report_selector import SalesReportSelector

        return SalesReportSelector.get_revenue_summary()

    @staticmethod
    def get_current_month_revenue_summary() -> dict[str, Any]:
        """
        Return total revenue and total order count for the current calendar month.

        The date window is [first day of current month, today] inclusive,
        using the server's local date so the boundary aligns with the
        project's configured TIME_ZONE.

        Returns:
            ``{"total_revenue": Decimal, "total_orders": int}``
            Both keys are always present with safe zero defaults.
        """
        from django.utils import timezone

        from reports.selectors.sales_report_selector import SalesReportSelector

        today: datetime.date = timezone.localdate()
        month_start: datetime.date = today.replace(day=1)

        return SalesReportSelector.get_revenue_summary(
            date_from=month_start,
            date_to=today,
        )

    @staticmethod
    def get_top_products_current_month(limit: int = 5) -> list[dict[str, Any]]:
        """
        Return the top-selling products for the current calendar month.

        Uses the same date window as ``get_current_month_revenue_summary``.
        Products are ranked by total revenue descending.

        Args:
            limit: Maximum number of products to return (default 5).

        Returns:
            List of dicts, each containing:
                product_id, product_name, sku, category,
                total_units_sold, total_revenue.
        """
        from django.utils import timezone

        from reports.selectors.stock_report_selector import StockReportSelector

        today: datetime.date = timezone.localdate()
        month_start: datetime.date = today.replace(day=1)

        return list(
            StockReportSelector.get_top_selling_products(
                date_from=month_start,
                date_to=today,
                limit=limit,
                order_by="revenue",
            )
        )
