"""
API tests for the reports application.

Tests the full HTTP request/response cycle.
Focus areas:
  - Authentication enforcement (401 for unauthenticated).
  - Permission enforcement (403 for wrong role).
  - Response envelope shape (success, data, message).
  - Pagination shape (count, results).
  - Key filter validation (400 for invalid params).
  - Content-Type headers for export formats.
"""

from __future__ import annotations

import pytest
from rest_framework import status

DAILY_SALES_URL = "/api/v1/reports/sales/daily/"
MONTHLY_SALES_URL = "/api/v1/reports/sales/monthly/"
LOW_STOCK_URL = "/api/v1/reports/products/low-stock/"
TOP_SELLING_URL = "/api/v1/reports/products/top-selling/"
DASHBOARD_URL = "/api/v1/reports/dashboard/"
EXPORT_URL = "/api/v1/reports/export/"


# ---------------------------------------------------------------------------
# Daily Sales
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestDailySalesAPI:
    """GET /api/v1/reports/sales/daily/"""

    def test_viewer_receives_200(self, viewer_client):
        response = viewer_client.get(DAILY_SALES_URL)
        assert response.status_code == status.HTTP_200_OK

    def test_unauthenticated_receives_401(self, api_client):
        response = api_client.get(DAILY_SALES_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_no_role_user_receives_403(self, denied_client):
        response = denied_client.get(DAILY_SALES_URL)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_response_envelope_has_success_and_data(self, viewer_client):
        response = viewer_client.get(DAILY_SALES_URL)
        assert response.data["success"] is True
        assert "data" in response.data

    def test_paginated_response_contains_count_and_results(self, viewer_client):
        response = viewer_client.get(DAILY_SALES_URL)
        data = response.data["data"]
        assert "count" in data
        assert "results" in data
        assert isinstance(data["results"], list)

    def test_invalid_date_range_returns_400(self, viewer_client):
        response = viewer_client.get(
            DAILY_SALES_URL, {"date_from": "2025-06-30", "date_to": "2025-01-01"}
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data["success"] is False

    def test_date_with_date_from_returns_400(self, viewer_client):
        response = viewer_client.get(
            DAILY_SALES_URL, {"date": "2025-06-01", "date_from": "2025-06-01"}
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_post_method_not_allowed(self, viewer_client):
        response = viewer_client.post(DAILY_SALES_URL, {})
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    def test_results_contain_required_fields(self, viewer_client, confirmed_order):
        response = viewer_client.get(DAILY_SALES_URL)
        results = response.data["data"]["results"]
        if results:
            row = results[0]
            for key in ("date", "total_orders", "total_revenue", "total_items_sold"):
                assert key in row


# ---------------------------------------------------------------------------
# Monthly Sales
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestMonthlySalesAPI:
    """GET /api/v1/reports/sales/monthly/"""

    def test_viewer_receives_200(self, viewer_client):
        response = viewer_client.get(MONTHLY_SALES_URL)
        assert response.status_code == status.HTTP_200_OK

    def test_unauthenticated_receives_401(self, api_client):
        response = api_client.get(MONTHLY_SALES_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_month_without_year_returns_400(self, viewer_client):
        response = viewer_client.get(MONTHLY_SALES_URL, {"month": "6"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data["success"] is False

    def test_year_filter_is_accepted(self, viewer_client):
        response = viewer_client.get(MONTHLY_SALES_URL, {"year": "2025"})
        assert response.status_code == status.HTTP_200_OK

    def test_results_contain_month_label(self, viewer_client, confirmed_order):
        response = viewer_client.get(MONTHLY_SALES_URL)
        results = response.data["data"]["results"]
        if results:
            assert "month_label" in results[0]


# ---------------------------------------------------------------------------
# Low Stock
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestLowStockAPI:
    """GET /api/v1/reports/products/low-stock/"""

    def test_viewer_receives_200(self, viewer_client):
        response = viewer_client.get(LOW_STOCK_URL)
        assert response.status_code == status.HTTP_200_OK

    def test_unauthenticated_receives_401(self, api_client):
        response = api_client.get(LOW_STOCK_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_no_role_user_receives_403(self, denied_client):
        response = denied_client.get(LOW_STOCK_URL)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_low_stock_product_appears_in_results(
        self, viewer_client, product_low_stock
    ):
        response = viewer_client.get(LOW_STOCK_URL)
        results = response.data["data"]["results"]
        product_ids = [row["product_id"] for row in results]
        assert product_low_stock.pk in product_ids

    def test_ok_stock_product_absent_from_results(
        self, viewer_client, product_ok_stock
    ):
        response = viewer_client.get(LOW_STOCK_URL)
        results = response.data["data"]["results"]
        product_ids = [row["product_id"] for row in results]
        assert product_ok_stock.pk not in product_ids

    def test_results_contain_stock_deficit_field(
        self, viewer_client, product_low_stock
    ):
        response = viewer_client.get(LOW_STOCK_URL)
        results = response.data["data"]["results"]
        assert len(results) >= 1
        assert "stock_deficit" in results[0]


# ---------------------------------------------------------------------------
# Top Selling
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestTopSellingAPI:
    """GET /api/v1/reports/products/top-selling/"""

    def test_viewer_receives_200(self, viewer_client):
        response = viewer_client.get(TOP_SELLING_URL)
        assert response.status_code == status.HTTP_200_OK

    def test_unauthenticated_receives_401(self, api_client):
        response = api_client.get(TOP_SELLING_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_results_contain_rank_field(self, viewer_client, confirmed_order):
        response = viewer_client.get(TOP_SELLING_URL)
        results = response.data["data"]["results"]
        if results:
            assert "rank" in results[0]
            assert results[0]["rank"] == 1

    def test_limit_param_caps_result_count(self, viewer_client, confirmed_order):
        response = viewer_client.get(TOP_SELLING_URL, {"limit": "1"})
        assert response.status_code == status.HTTP_200_OK
        results = response.data["data"]["results"]
        assert len(results) <= 1


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestDashboardAPI:
    """GET /api/v1/reports/dashboard/"""

    _KPI_KEYS = {
        "total_revenue_all_time",
        "total_orders_all_time",
        "current_month_revenue",
        "current_month_orders",
        "low_stock_count",
        "out_of_stock_count",
        "top_products_this_month",
    }

    def test_viewer_receives_200(self, viewer_client):
        response = viewer_client.get(DASHBOARD_URL)
        assert response.status_code == status.HTTP_200_OK

    def test_unauthenticated_receives_401(self, api_client):
        response = api_client.get(DASHBOARD_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_no_role_user_receives_403(self, denied_client):
        response = denied_client.get(DASHBOARD_URL)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_response_contains_all_kpi_keys(self, viewer_client):
        response = viewer_client.get(DASHBOARD_URL)
        data = response.data["data"]
        assert self._KPI_KEYS.issubset(data.keys())

    def test_top_products_is_a_list(self, viewer_client):
        response = viewer_client.get(DASHBOARD_URL)
        assert isinstance(response.data["data"]["top_products_this_month"], list)


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestExportAPI:
    """GET /api/v1/reports/export/<report_type>/"""

    def test_csv_export_content_type(self, viewer_client):
        url = f"{EXPORT_URL}daily-sales/?format=csv"
        response = viewer_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert "text/csv" in response["Content-Type"]

    def test_excel_export_content_type(self, viewer_client):
        url = f"{EXPORT_URL}daily-sales/?format=excel"
        response = viewer_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert "spreadsheetml" in response["Content-Type"]

    def test_pdf_export_content_type(self, viewer_client):
        url = f"{EXPORT_URL}daily-sales/?format=pdf"
        response = viewer_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert "application/pdf" in response["Content-Type"]

    def test_invalid_report_type_returns_400(self, viewer_client):
        url = f"{EXPORT_URL}unknown-report/?format=csv"
        response = viewer_client.get(url)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_unauthenticated_export_returns_401(self, api_client):
        url = f"{EXPORT_URL}daily-sales/?format=csv"
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_post_on_export_not_allowed(self, viewer_client):
        url = f"{EXPORT_URL}daily-sales/?format=csv"
        response = viewer_client.post(url, {})
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
