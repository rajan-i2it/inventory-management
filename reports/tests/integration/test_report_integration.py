"""
Integration tests for the reports application.

These tests exercise the full pipeline:
    service → selector → custom queryset → ORM → database.

They verify the *accuracy* of aggregated and annotated values rather than just
shape/structure — complementing the service unit tests.
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.utils import timezone

from reports.services.daily_sales_service import DailySalesService
from reports.services.low_stock_service import LowStockService
from reports.services.top_selling_service import TopSellingService


# ---------------------------------------------------------------------------
# Daily sales — revenue accuracy
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestDailySalesAccuracy:
    """Verify that aggregated revenue and order counts are numerically correct."""

    def test_empty_result_when_no_orders(self):
        result = DailySalesService.get_daily_sales_report({})
        assert result == []

    def test_revenue_matches_unit_price_times_quantity(self, confirmed_order, product):
        """
        confirmed_order has 1 × £999.99.
        total_revenue in the report must equal 999.99.
        """
        result = DailySalesService.get_daily_sales_report({})
        assert len(result) == 1
        row = result[0]
        assert row["total_revenue"] == Decimal("999.99")

    def test_total_orders_counts_distinct_orders(self, confirmed_order):
        result = DailySalesService.get_daily_sales_report({})
        assert len(result) == 1
        assert result[0]["total_orders"] == 1

    def test_total_items_sold_equals_quantity(self, confirmed_order):
        """confirmed_order has quantity=1, so total_items_sold must be 1."""
        result = DailySalesService.get_daily_sales_report({})
        assert result[0]["total_items_sold"] == 1

    def test_average_order_value_matches_revenue_over_orders(self, confirmed_order):
        """AOV = total_revenue / total_orders = 999.99 / 1 = 999.99."""
        result = DailySalesService.get_daily_sales_report({})
        row = result[0]
        expected_aov = row["total_revenue"] / row["total_orders"]
        assert row["average_order_value"] == expected_aov


# ---------------------------------------------------------------------------
# Low stock — deficit accuracy
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestLowStockAccuracy:
    """Verify that stock_deficit is correctly computed."""

    def test_stock_deficit_equals_threshold_minus_quantity(self, product_low_stock):
        """
        product_low_stock has quantity=3, threshold=10.
        Expected deficit = 10 − 3 = 7.
        """
        result = list(LowStockService.get_low_stock_report({}))
        assert len(result) == 1
        row = result[0]
        assert row["current_stock"] == 3
        assert row["reorder_threshold"] == 10
        assert row["stock_deficit"] == 7

    def test_sku_and_product_name_are_correct(self, product_low_stock):
        result = list(LowStockService.get_low_stock_report({}))
        row = result[0]
        assert row["sku"] == product_low_stock.sku
        assert row["product_name"] == product_low_stock.name

    def test_ok_stock_product_excluded(self, product_ok_stock):
        result = list(LowStockService.get_low_stock_report({}))
        assert result == []


# ---------------------------------------------------------------------------
# Top selling — rank and ordering accuracy
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestTopSellingAccuracy:
    """Verify rank injection and correct revenue aggregation."""

    def test_product_revenue_matches_quantity_times_unit_price(
        self, confirmed_order, product
    ):
        """
        confirmed_order: 1 unit at £999.99 → total_revenue should be 999.99.
        """
        result = TopSellingService.get_top_selling_products({})
        assert len(result) == 1
        assert result[0]["total_revenue"] == Decimal("999.99")

    def test_ranks_are_contiguous_from_one(self, multi_day_orders):
        result = TopSellingService.get_top_selling_products({
            # Use a wide date range to capture all multi_day_orders
            "date_from": timezone.localdate().replace(day=1),
            "date_to": timezone.localdate(),
        })
        ranks = [row["rank"] for row in result]
        assert ranks == list(range(1, len(result) + 1))

    def test_product_sku_in_results(self, confirmed_order, product):
        result = TopSellingService.get_top_selling_products({})
        assert result[0]["sku"] == product.sku
