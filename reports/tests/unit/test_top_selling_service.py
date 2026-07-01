"""
Unit tests for TopSellingService.

Covers:
  - Rank is injected as a 1-based sequential integer.
  - Default date window (current calendar month) is applied when no dates given.
  - Products with sales appear; products without sales are absent.
"""

from __future__ import annotations

import pytest

from reports.services.top_selling_service import TopSellingService

_EXPECTED_KEYS = {
    "rank",
    "product_id",
    "product_name",
    "sku",
    "category",
    "total_units_sold",
    "total_revenue",
}


@pytest.mark.django_db
class TestTopSellingServiceGetTopSellingProducts:
    """Tests for TopSellingService.get_top_selling_products()."""

    def test_returns_list(self):
        result = TopSellingService.get_top_selling_products({})
        assert isinstance(result, list)

    def test_returns_empty_list_when_no_orders(self, product):
        result = TopSellingService.get_top_selling_products({})
        assert result == []

    def test_product_with_order_appears_in_results(self, confirmed_order, product):
        result = TopSellingService.get_top_selling_products({})
        assert len(result) >= 1

    def test_each_row_has_required_keys(self, confirmed_order):
        result = TopSellingService.get_top_selling_products({})
        assert len(result) >= 1
        for row in result:
            assert _EXPECTED_KEYS.issubset(row.keys())

    def test_rank_is_1_based_sequential(self, confirmed_order):
        result = TopSellingService.get_top_selling_products({})
        ranks = [row["rank"] for row in result]
        assert ranks == list(range(1, len(result) + 1))

    def test_rank_starts_at_one(self, confirmed_order):
        result = TopSellingService.get_top_selling_products({})
        assert result[0]["rank"] == 1

    def test_total_units_sold_is_positive(self, confirmed_order):
        result = TopSellingService.get_top_selling_products({})
        assert all(row["total_units_sold"] > 0 for row in result)

    def test_total_revenue_is_positive(self, confirmed_order):
        result = TopSellingService.get_top_selling_products({})
        assert all(row["total_revenue"] > 0 for row in result)

    def test_limit_param_caps_results(self, multi_day_orders, product):
        """With limit=1 the service must return at most 1 row."""
        result = TopSellingService.get_top_selling_products({"limit": 1})
        assert len(result) <= 1

    def test_applies_default_month_window_without_raising(self):
        """No date filters → service defaults to current month, no exception."""
        result = TopSellingService.get_top_selling_products({})
        assert isinstance(result, list)
