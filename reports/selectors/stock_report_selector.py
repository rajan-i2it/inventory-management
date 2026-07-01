"""
Stock report selector.

Read-only data retrieval for product and inventory-related reports.
All ORM work is delegated to StockReportQuerySet.  This layer handles:
  - Transparent pass-through of all parameters to the correct QuerySet method.
  - Scalar count helpers for dashboard KPI cards.

No business logic lives here — only data retrieval.
"""

from __future__ import annotations

import datetime
from typing import Any


class StockReportSelector:
    """Read-only query helpers for product stock reporting data."""

    @staticmethod
    def get_low_stock_products(
        threshold: int | None = None,
        category_id: int | None = None,
    ) -> Any:
        """
        Return active products at or below their stock threshold.

        Delegates to ``StockReportQuerySet.low_stock_products``.

        When ``threshold`` is ``None``, each product is compared against its
        own model-level ``reorder_threshold`` field.  When a value is supplied,
        all products are compared against that single ceiling.

        Result is ordered by ``stock_deficit`` descending (most critical first).

        Args:
            threshold:   Caller-supplied stock ceiling override (optional).
            category_id: Restrict to products in this category PK (optional).

        Returns:
            ValuesQuerySet with keys: product_id, product_name, sku, category,
            current_stock, reorder_threshold, stock_deficit.
        """
        from reports.selectors.querysets import StockReportQuerySet

        return StockReportQuerySet.low_stock_products(
            threshold=threshold,
            category_id=category_id,
        )

    @staticmethod
    def get_top_selling_products(
        date_from: datetime.date | None = None,
        date_to: datetime.date | None = None,
        category_id: int | None = None,
        limit: int = 10,
        order_by: str = "revenue",
    ) -> Any:
        """
        Return active products ranked by sales performance within the date window.

        Delegates to ``StockReportQuerySet.top_selling_products``.

        Args:
            date_from:   Inclusive lower bound on order creation date (optional).
            date_to:     Inclusive upper bound on order creation date (optional).
            category_id: Restrict to products in this category PK (optional).
            limit:       Maximum rows returned (applied as SQL LIMIT).
            order_by:    ``"revenue"`` (default) or ``"units"``.

        Returns:
            ValuesQuerySet with keys: product_id, product_name, sku, category,
            total_units_sold, total_revenue.
        """
        from reports.selectors.querysets import StockReportQuerySet

        return StockReportQuerySet.top_selling_products(
            date_from=date_from,
            date_to=date_to,
            category_id=category_id,
            limit=limit,
            order_by=order_by,
        )

    @staticmethod
    def get_low_stock_count(threshold: int | None = None) -> int:
        """
        Return the count of active products at or below the threshold.

        Used by ``DashboardService`` for the low-stock KPI card.
        Calls the same QuerySet as ``get_low_stock_products`` and appends
        ``.count()`` so only a COUNT(*) query is issued — no rows are fetched.

        Args:
            threshold: Caller-supplied stock ceiling (optional; defaults to
                       each product's own ``reorder_threshold`` field).

        Returns:
            Integer count of low-stock products.
        """
        from reports.selectors.querysets import StockReportQuerySet

        return StockReportQuerySet.low_stock_products(threshold=threshold).count()

    @staticmethod
    def get_out_of_stock_count() -> int:
        """
        Return the count of active products with zero units on hand.

        Used by ``DashboardService`` for the out-of-stock KPI card.

        Returns:
            Integer count.
        """
        from reports.selectors.querysets import StockReportQuerySet

        return StockReportQuerySet.out_of_stock_count()
