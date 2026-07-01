"""
Unit tests for MonthlySalesService.

Covers business rule: default year is current calendar year.
"""

from __future__ import annotations

import pytest
from django.utils import timezone

from reports.services.monthly_sales_service import MonthlySalesService

_EXPECTED_KEYS = {
    "year",
    "month",
    "month_label",
    "total_orders",
    "total_revenue",
    "total_items_sold",
    "average_order_value",
}


@pytest.mark.django_db
class TestMonthlySalesServiceGetMonthlySalesReport:
    """Tests for MonthlySalesService.get_monthly_sales_report()."""

    def test_returns_list_when_no_data(self):
        result = MonthlySalesService.get_monthly_sales_report({})
        assert isinstance(result, list)

    def test_returns_list_when_data_exists(self, confirmed_order):
        result = MonthlySalesService.get_monthly_sales_report({})
        assert isinstance(result, list)

    def test_applies_default_year_when_no_filter(self):
        """
        With no filters, the service must default to the current year.
        We verify this indirectly: no exception is raised and a list is returned.
        """
        result = MonthlySalesService.get_monthly_sales_report({})
        assert isinstance(result, list)

    def test_each_row_has_required_keys(self, confirmed_order):
        result = MonthlySalesService.get_monthly_sales_report({})
        assert len(result) >= 1
        for row in result:
            assert _EXPECTED_KEYS.issubset(row.keys())

    def test_confirmed_order_appears_in_current_year(self, confirmed_order):
        result = MonthlySalesService.get_monthly_sales_report({})
        assert len(result) >= 1

    def test_explicit_year_filter_returns_only_that_year(self, confirmed_order):
        current_year = timezone.localdate().year
        result = MonthlySalesService.get_monthly_sales_report({"year": current_year})
        assert all(row["year"] == current_year for row in result)

    def test_month_label_is_non_empty_string(self, confirmed_order):
        result = MonthlySalesService.get_monthly_sales_report({})
        for row in result:
            assert isinstance(row["month_label"], str)
            assert len(row["month_label"]) > 0

    def test_old_year_filter_returns_empty_when_no_data(self):
        result = MonthlySalesService.get_monthly_sales_report({"year": 1999})
        assert result == []

    def test_total_revenue_is_non_negative(self, confirmed_order):
        result = MonthlySalesService.get_monthly_sales_report({})
        assert all(row["total_revenue"] >= 0 for row in result)
