"""
Unit tests for LowStockService.

Covers:
  - Products below per-product reorder_threshold appear in results.
  - Products above threshold do not appear.
  - A caller-supplied threshold overrides the per-product default.
"""

from __future__ import annotations

import pytest

from reports.services.low_stock_service import LowStockService

_EXPECTED_KEYS = {
    "product_id",
    "product_name",
    "sku",
    "category",
    "current_stock",
    "reorder_threshold",
    "stock_deficit",
}


@pytest.mark.django_db
class TestLowStockServiceGetLowStockReport:
    """Tests for LowStockService.get_low_stock_report()."""

    def test_returns_queryset_or_list(self):
        result = LowStockService.get_low_stock_report({})
        # Accept either a QuerySet or list — both are valid from the selector.
        assert hasattr(result, "__iter__")

    def test_no_products_returns_empty(self):
        result = list(LowStockService.get_low_stock_report({}))
        assert result == []

    def test_low_stock_product_appears_in_results(self, product_low_stock):
        """product_low_stock has qty=3, threshold=10 — must appear."""
        result = list(LowStockService.get_low_stock_report({}))
        product_ids = [row["product_id"] for row in result]
        assert product_low_stock.pk in product_ids

    def test_ok_stock_product_absent_from_results(self, product_ok_stock):
        """product_ok_stock has qty=50, threshold=10 — must NOT appear."""
        result = list(LowStockService.get_low_stock_report({}))
        product_ids = [row["product_id"] for row in result]
        assert product_ok_stock.pk not in product_ids

    def test_low_and_ok_stock_products_filtered_correctly(
        self, product_low_stock, product_ok_stock
    ):
        result = list(LowStockService.get_low_stock_report({}))
        product_ids = [row["product_id"] for row in result]
        assert product_low_stock.pk in product_ids
        assert product_ok_stock.pk not in product_ids

    def test_each_row_has_required_keys(self, product_low_stock):
        result = list(LowStockService.get_low_stock_report({}))
        assert len(result) >= 1
        for row in result:
            assert _EXPECTED_KEYS.issubset(row.keys())

    def test_stock_deficit_is_positive(self, product_low_stock):
        """stock_deficit = reorder_threshold - current_stock must be > 0."""
        result = list(LowStockService.get_low_stock_report({}))
        assert all(row["stock_deficit"] > 0 for row in result)

    def test_custom_threshold_overrides_per_product_default(
        self, product_ok_stock
    ):
        """
        product_ok_stock has qty=50, per-product threshold=10.
        Passing threshold=100 should include it (50 < 100).
        """
        result = list(LowStockService.get_low_stock_report({"threshold": 100}))
        product_ids = [row["product_id"] for row in result]
        assert product_ok_stock.pk in product_ids

    def test_category_filter_excludes_other_categories(
        self, product_low_stock, category
    ):
        """Filtering by an unrelated category_id returns no results."""
        result = list(
            LowStockService.get_low_stock_report({"category_id": 99999})
        )
        assert result == []
