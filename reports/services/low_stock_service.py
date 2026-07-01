"""
Low stock service.

Single responsibility: orchestrate the low stock products report.

Business rules owned here:
  - Threshold resolution: a caller-supplied threshold overrides the per-product
    model default; ``None`` means each product is compared against its own
    ``InventoryRecord.reorder_threshold`` field (handled in the QuerySet layer).
  - All data retrieval is delegated to StockReportSelector.
  - No ORM access, no serializer logic.
"""

from __future__ import annotations

from typing import Any


class LowStockService:
    """Orchestrates the low stock products report."""

    @staticmethod
    def get_low_stock_report(filters: dict) -> Any:
        """
        Return active products at or below their effective stock threshold.

        Business rule — threshold resolution:
            ``filters["threshold"]`` is optional.  When present it acts as a
            global ceiling for all products (useful for ad-hoc "show me anything
            below 20 units" queries).  When absent, each product is compared
            against its own ``InventoryRecord.reorder_threshold`` — the value
            set by the stock management team per SKU.  The resolution itself is
            implemented in the QuerySet layer; the service simply passes the
            value (or ``None``) through.

        Args:
            filters: Validated data from ``LowStockFilterSerializer``.
                     Accepted keys (all optional): threshold, category_id.

        Returns:
            ValuesQuerySet ordered by stock_deficit descending, each row
            containing: product_id, product_name, sku, category,
            current_stock, reorder_threshold, stock_deficit.
        """
        from reports.selectors.stock_report_selector import StockReportSelector

        return StockReportSelector.get_low_stock_products(
            threshold=filters.get("threshold"),
            category_id=filters.get("category_id"),
        )
