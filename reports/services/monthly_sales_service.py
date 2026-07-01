"""
Monthly sales service.

Single responsibility: orchestrate the monthly sales report.

Business rules owned here:
  - Default year: current calendar year when the caller supplies no year filter.
  - All data retrieval is delegated to SalesReportSelector.
  - No ORM access, no serializer logic.
"""

from __future__ import annotations

from typing import Any


class MonthlySalesService:
    """Orchestrates the monthly sales report."""

    @staticmethod
    def get_monthly_sales_report(filters: dict) -> list[dict[str, Any]]:
        """
        Return monthly sales aggregates for the requested year / month range.

        Business rule — default year:
            When none of ``year``, ``month``, ``year_from``, or ``year_to``
            are present in ``filters``, the report defaults to the current
            calendar year.  This gives a meaningful out-of-the-box response
            without returning potentially years of data.

        Args:
            filters: Validated data from ``MonthlySalesFilterSerializer``.
                     Accepted keys (all optional): year, month, year_from, year_to.

        Returns:
            List of dicts ordered by year and month descending, each containing:
            year, month, month_label, total_orders, total_revenue,
            total_items_sold, average_order_value.
        """
        from django.utils import timezone

        from reports.selectors.sales_report_selector import SalesReportSelector

        year: int | None = filters.get("year")
        month: int | None = filters.get("month")
        year_from: int | None = filters.get("year_from")
        year_to: int | None = filters.get("year_to")

        # Apply default year when the caller provides no year constraints.
        if not any([year, month, year_from, year_to]):
            year = timezone.localdate().year

        return SalesReportSelector.get_monthly_sales(
            year=year,
            month=month,
            year_from=year_from,
            year_to=year_to,
        )
