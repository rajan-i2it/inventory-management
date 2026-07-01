"""
Daily sales service.

Single responsibility: orchestrate the daily sales report.

Business rules owned here:
  - Default date window: last 30 days when the caller supplies no date filter.
  - All data retrieval is delegated to SalesReportSelector.
  - No ORM access, no serializer logic.
"""

from __future__ import annotations

import datetime
from datetime import timedelta
from typing import Any


class DailySalesService:
    """Orchestrates the daily sales report."""

    # Default lookback when no date filter is supplied by the caller.
    _DEFAULT_LOOKBACK_DAYS: int = 30

    @staticmethod
    def get_daily_sales_report(filters: dict) -> list[dict[str, Any]]:
        """
        Return daily sales aggregates for the requested date window.

        Business rule — default window:
            When none of ``date``, ``date_from``, or ``date_to`` are present
            in ``filters``, the report covers the last 30 calendar days
            (today inclusive).  This prevents an unintentional full-table
            scan and gives the API a useful out-of-the-box response.

        Args:
            filters: Validated data from ``DailySalesFilterSerializer``.
                     Accepted keys (all optional): date, date_from, date_to.

        Returns:
            List of dicts ordered by date descending, each containing:
            date, total_orders, total_revenue,
            total_items_sold, average_order_value.
        """
        from django.utils import timezone

        from reports.selectors.sales_report_selector import SalesReportSelector

        date: datetime.date | None = filters.get("date")
        date_from: datetime.date | None = filters.get("date_from")
        date_to: datetime.date | None = filters.get("date_to")

        # Apply default date window when the caller provides no date constraints.
        if not date and not date_from and not date_to:
            today = timezone.localdate()
            date_from = today - timedelta(days=DailySalesService._DEFAULT_LOOKBACK_DAYS - 1)
            date_to = today

        return SalesReportSelector.get_daily_sales(
            date=date,
            date_from=date_from,
            date_to=date_to,
        )
