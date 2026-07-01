"""
Sales report selector.

Read-only data retrieval for sales-related reports.
All ORM work is delegated to SalesReportQuerySet; this layer adds:
  - Exact-date shortcut handling (``date`` → ``date_from=date_to=date``).
  - Average-order-value derivation (computed in Python to avoid non-portable
    SQL division between two aggregated columns in MySQL).
  - Month-label attachment for monthly rows.

No business logic lives here — only data retrieval and lightweight
post-processing of raw query results.
"""

from __future__ import annotations

import calendar
import datetime
from decimal import Decimal
from typing import Any


class SalesReportSelector:
    """Read-only query helpers for sales reporting data."""

    @staticmethod
    def get_daily_sales(
        date_from: datetime.date | None = None,
        date_to: datetime.date | None = None,
        date: datetime.date | None = None,
    ) -> list[dict[str, Any]]:
        """
        Return daily sales aggregates ordered by date descending.

        Delegates the GROUP BY query to ``SalesReportQuerySet.daily_aggregated``
        then computes ``average_order_value`` in Python (avoids a MySQL-
        incompatible division of two aggregated expressions inside SQL).

        Args:
            date_from: Inclusive lower bound (optional).
            date_to:   Inclusive upper bound (optional).
            date:      Exact date; when set, overrides date_from / date_to.

        Returns:
            List of dicts, each containing:
                date, total_orders, total_revenue,
                total_items_sold, average_order_value.
        """
        from reports.selectors.querysets import SalesReportQuerySet

        # Exact-date shortcut: treat ``date`` as a single-day range.
        if date:
            date_from = date_to = date

        qs = SalesReportQuerySet.daily_aggregated(
            date_from=date_from,
            date_to=date_to,
        )

        result: list[dict[str, Any]] = []
        for row in qs:
            orders = row["total_orders"] or 0
            revenue: Decimal = row["total_revenue"] or Decimal("0.00")
            row["average_order_value"] = (
                (revenue / orders).quantize(Decimal("0.01")) if orders else Decimal("0.00")
            )
            result.append(row)

        return result

    @staticmethod
    def get_monthly_sales(
        year: int | None = None,
        month: int | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Return monthly sales aggregates ordered by year and month descending.

        Delegates the GROUP BY query to ``SalesReportQuerySet.monthly_aggregated``
        then enriches each row with:
          - ``month_label``          – human-readable string, e.g. "January 2025".
          - ``average_order_value``  – computed in Python.

        Args:
            year:      Filter to a single calendar year (optional).
            month:     Filter to a single month within ``year`` (optional).
            year_from: Inclusive lower year bound (optional).
            year_to:   Inclusive upper year bound (optional).

        Returns:
            List of dicts, each containing:
                year, month, month_label, total_orders, total_revenue,
                total_items_sold, average_order_value.
        """
        from reports.selectors.querysets import SalesReportQuerySet

        qs = SalesReportQuerySet.monthly_aggregated(
            year=year,
            month=month,
            year_from=year_from,
            year_to=year_to,
        )

        result: list[dict[str, Any]] = []
        for row in qs:
            year_val: int = row["year"]
            month_val: int = row["month"]
            orders: int = row["total_orders"] or 0
            revenue: Decimal = row["total_revenue"] or Decimal("0.00")

            row["month_label"] = f"{calendar.month_name[month_val]} {year_val}"
            row["average_order_value"] = (
                (revenue / orders).quantize(Decimal("0.01")) if orders else Decimal("0.00")
            )
            result.append(row)

        return result

    @staticmethod
    def get_revenue_summary(
        date_from: datetime.date | None = None,
        date_to: datetime.date | None = None,
    ) -> dict[str, Any]:
        """
        Return a single aggregate dict for KPI cards.

        Delegates directly to ``SalesReportQuerySet.revenue_summary``.
        The result always contains safe zero-defaults so callers never
        need to guard against ``None`` values.

        Args:
            date_from: Inclusive lower bound (optional).
            date_to:   Inclusive upper bound (optional).

        Returns:
            Dict: ``{"total_revenue": Decimal, "total_orders": int}``
        """
        from reports.selectors.querysets import SalesReportQuerySet

        return SalesReportQuerySet.revenue_summary(
            date_from=date_from,
            date_to=date_to,
        )
