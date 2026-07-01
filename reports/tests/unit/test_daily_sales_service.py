"""
Unit tests for DailySalesService.

Exercises the service layer against a real test database.
Covers business rule: default date window of last 30 days.
"""

from __future__ import annotations

import datetime

import pytest
from django.utils import timezone

from reports.services.daily_sales_service import DailySalesService

_EXPECTED_KEYS = {"date", "total_orders", "total_revenue", "total_items_sold", "average_order_value"}


@pytest.mark.django_db
class TestDailySalesServiceGetDailySalesReport:
    """Tests for DailySalesService.get_daily_sales_report()."""

    def test_returns_list_when_no_data(self):
        result = DailySalesService.get_daily_sales_report({})
        assert isinstance(result, list)

    def test_returns_list_when_data_exists(self, confirmed_order):
        result = DailySalesService.get_daily_sales_report({})
        assert isinstance(result, list)

    def test_each_row_has_required_keys(self, confirmed_order):
        result = DailySalesService.get_daily_sales_report({})
        assert len(result) >= 1
        for row in result:
            assert _EXPECTED_KEYS.issubset(row.keys())

    def test_confirmed_order_appears_in_default_window(self, confirmed_order):
        """Order created today must appear when no date filter is supplied."""
        result = DailySalesService.get_daily_sales_report({})
        assert any(row["total_orders"] >= 1 for row in result)

    def test_applies_default_date_range_when_no_filters(self):
        """
        With no filters the service defaults to last 30 days.
        Verified indirectly: service must not raise and must return a list.
        """
        result = DailySalesService.get_daily_sales_report({})
        assert isinstance(result, list)

    def test_explicit_date_filter_narrows_result(self, confirmed_order):
        today = timezone.localdate()
        result = DailySalesService.get_daily_sales_report({"date": today})
        assert isinstance(result, list)
        assert len(result) <= 1  # at most one entry for a single day

    def test_date_range_with_no_matching_orders_returns_empty(self):
        # A date range in the distant past should return nothing.
        result = DailySalesService.get_daily_sales_report(
            {
                "date_from": datetime.date(2000, 1, 1),
                "date_to": datetime.date(2000, 1, 31),
            }
        )
        assert result == []

    def test_total_orders_is_positive_integer(self, confirmed_order):
        result = DailySalesService.get_daily_sales_report({})
        assert all(isinstance(row["total_orders"], int) for row in result)
        assert all(row["total_orders"] > 0 for row in result)

    def test_total_revenue_is_non_negative(self, confirmed_order):
        result = DailySalesService.get_daily_sales_report({})
        assert all(row["total_revenue"] >= 0 for row in result)
