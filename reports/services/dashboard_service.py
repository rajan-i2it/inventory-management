"""
Dashboard service.

Single responsibility: assemble all KPI statistics for the management dashboard.

Combines results from three DashboardSelector calls and two StockReportSelector
scalar calls into one flat dictionary whose keys match ``DashboardStatsSerializer``
field names exactly.

Business rules owned here:
  - Which selectors to call and how to merge their results.
  - No ORM access, no serializer logic.
"""

from __future__ import annotations

from typing import Any


class DashboardService:
    """Orchestrates dashboard KPI statistics."""

    @staticmethod
    def get_dashboard_stats() -> dict[str, Any]:
        """
        Return a single dict of high-level KPI statistics.

        Calls are kept sequential (not parallelised) because Django's ORM is
        synchronous and connection-pool contention in a single request is not
        a concern for a dashboard endpoint that is expected to be cached.

        Returns:
            Dict with keys matching ``DashboardStatsSerializer``:
                total_revenue_all_time         (Decimal)
                total_revenue_current_month    (Decimal)
                total_orders_all_time          (int)
                total_orders_current_month     (int)
                low_stock_product_count        (int)
                out_of_stock_product_count     (int)
                top_products_current_month     (list[dict])
        """
        from reports.selectors.dashboard_selector import DashboardSelector
        from reports.selectors.stock_report_selector import StockReportSelector

        all_time = DashboardSelector.get_all_time_revenue_summary()
        current_month = DashboardSelector.get_current_month_revenue_summary()
        top_products = DashboardSelector.get_top_products_current_month(limit=5)

        return {
            "total_revenue_all_time": all_time["total_revenue"],
            "total_revenue_current_month": current_month["total_revenue"],
            "total_orders_all_time": all_time["total_orders"],
            "total_orders_current_month": current_month["total_orders"],
            "low_stock_product_count": StockReportSelector.get_low_stock_count(),
            "out_of_stock_product_count": StockReportSelector.get_out_of_stock_count(),
            "top_products_current_month": top_products,
        }
