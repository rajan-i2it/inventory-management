"""
Top selling products service.

Single responsibility: orchestrate the top selling products report.

Business rules owned here:
  - Default date window: current calendar month when the caller supplies no dates.
  - Sequential rank numbers (1-based) are attached to each row here in the
    service, not in the selector or view.
  - All data retrieval is delegated to StockReportSelector.
  - No ORM access, no serializer logic.
"""

from __future__ import annotations

from typing import Any


class TopSellingService:
    """Orchestrates the top selling products report."""

    @staticmethod
    def get_top_selling_products(filters: dict) -> list[dict[str, Any]]:
        """
        Return active products ranked by sales performance within the date window.

        Business rules:
            1. Default date window — when neither ``date_from`` nor ``date_to``
               is provided, the window is set to the current calendar month
               (first day of the month to today inclusive).  This gives a
               meaningful default without an unbounded historical scan.

            2. Rank injection — a sequential ``rank`` field (starting at 1) is
               attached to each row after data retrieval.  The rank reflects
               the SQL ORDER BY applied in the QuerySet layer, so it is always
               consistent with ``total_revenue`` / ``total_units_sold`` ordering.

        Args:
            filters: Validated data from ``TopSellingFilterSerializer``.
                     Accepted keys (all optional): date_from, date_to,
                     category_id, limit (default 10), order_by (default "revenue").

        Returns:
            List of dicts ordered by the chosen ranking criterion descending,
            each containing: rank, product_id, product_name, sku, category,
            total_units_sold, total_revenue.
        """
        from django.utils import timezone

        from reports.selectors.stock_report_selector import StockReportSelector

        date_from = filters.get("date_from")
        date_to = filters.get("date_to")

        # Default to the current calendar month when no date window is provided.
        if not date_from and not date_to:
            today = timezone.localdate()
            date_from = today.replace(day=1)
            date_to = today

        rows: list[dict[str, Any]] = list(
            StockReportSelector.get_top_selling_products(
                date_from=date_from,
                date_to=date_to,
                category_id=filters.get("category_id"),
                limit=filters.get("limit", 10),
                order_by=filters.get("order_by", "revenue"),
            )
        )

        # Attach 1-based sequential rank — the ordering is guaranteed by the QuerySet.
        for rank, row in enumerate(rows, start=1):
            row["rank"] = rank

        return rows
