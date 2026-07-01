"""
API tests for all products endpoints.

Covers permission enforcement, response shape, status codes, and key
business rules for Category, Product, and Inventory endpoints.
"""

import pytest
from rest_framework import status

# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------

CATEGORIES_URL = "/api/v1/products/categories/"
PRODUCTS_URL = "/api/v1/products/"
LOW_STOCK_URL = "/api/v1/products/inventory/low-stock/"


def category_url(pk):   return f"/api/v1/products/categories/{pk}/"
def product_url(pk):    return f"/api/v1/products/{pk}/"
def archive_url(pk):    return f"/api/v1/products/{pk}/archive/"
def inventory_url(pk):  return f"/api/v1/products/{pk}/inventory/"
def adjust_url(pk):     return f"/api/v1/products/{pk}/inventory/adjust/"


# ===========================================================================
# Category — list / create
# ===========================================================================

@pytest.mark.django_db
class TestCategoryListAPI:
    """GET /api/v1/products/categories/"""

    def test_authenticated_user_can_list_categories(self, staff_api_client, category):
        response = staff_api_client.get(CATEGORIES_URL)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_list_returns_category_fields(self, staff_api_client, category):
        response = staff_api_client.get(CATEGORIES_URL)
        result = response.data["data"][0]
        assert "id" in result
        assert "name" in result
        assert "slug" in result

    def test_inactive_category_is_excluded(self, staff_api_client, inactive_category):
        response = staff_api_client.get(CATEGORIES_URL)
        names = [c["name"] for c in response.data["data"]]
        assert inactive_category.name not in names

    def test_unauthenticated_cannot_list_categories(self, api_client):
        response = api_client.get(CATEGORIES_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_search_by_name_filters_results(self, staff_api_client, category, child_category):
        response = staff_api_client.get(CATEGORIES_URL, {"search": "Electronics"})
        names = [c["name"] for c in response.data["data"]]
        assert "Electronics" in names
        assert "Smartphones" not in names


@pytest.mark.django_db
class TestCategoryCreateAPI:
    """POST /api/v1/products/categories/"""

    VALID_PAYLOAD = {"name": "Furniture", "description": "Home furniture."}

    def test_manager_can_create_category(self, manager_api_client):
        response = manager_api_client.post(CATEGORIES_URL, self.VALID_PAYLOAD)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["success"] is True

    def test_admin_can_create_category(self, admin_api_client):
        response = admin_api_client.post(CATEGORIES_URL, self.VALID_PAYLOAD)
        assert response.status_code == status.HTTP_201_CREATED

    def test_created_category_data_is_returned(self, manager_api_client):
        response = manager_api_client.post(CATEGORIES_URL, self.VALID_PAYLOAD)
        assert response.data["data"]["name"] == "Furniture"
        assert "slug" in response.data["data"]

    def test_staff_cannot_create_category(self, staff_api_client):
        response = staff_api_client.post(CATEGORIES_URL, self.VALID_PAYLOAD)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_cannot_create_category(self, api_client):
        response = api_client.post(CATEGORIES_URL, self.VALID_PAYLOAD)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_missing_name_returns_400(self, manager_api_client):
        response = manager_api_client.post(CATEGORIES_URL, {"description": "No name"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_invalid_parent_id_returns_400(self, manager_api_client):
        response = manager_api_client.post(
            CATEGORIES_URL, {**self.VALID_PAYLOAD, "parent_id": 99999}
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestCategoryDetailAPI:
    """GET /PATCH /DELETE /api/v1/products/categories/<pk>/"""

    def test_authenticated_user_can_retrieve_category(self, staff_api_client, category):
        response = staff_api_client.get(category_url(category.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["name"] == category.name

    def test_nonexistent_category_returns_404(self, staff_api_client):
        response = staff_api_client.get(category_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_manager_can_update_category(self, manager_api_client, category):
        response = manager_api_client.patch(
            category_url(category.pk), {"name": "Updated Electronics"}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["name"] == "Updated Electronics"

    def test_staff_cannot_update_category(self, staff_api_client, category):
        response = staff_api_client.patch(
            category_url(category.pk), {"name": "Hacked"}
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_manager_can_delete_empty_category(self, manager_api_client, category):
        response = manager_api_client.delete(category_url(category.pk))
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_delete_category_with_children_returns_422(
        self, manager_api_client, category, child_category
    ):
        response = manager_api_client.delete(category_url(category.pk))
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_delete_category_with_active_products_returns_422(
        self, manager_api_client, category, product
    ):
        response = manager_api_client.delete(category_url(category.pk))
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_staff_cannot_delete_category(self, staff_api_client, category):
        response = staff_api_client.delete(category_url(category.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ===========================================================================
# Product — list / create
# ===========================================================================

@pytest.mark.django_db
class TestProductListAPI:
    """GET /api/v1/products/"""

    def test_authenticated_user_can_list_products(self, staff_api_client, product):
        response = staff_api_client.get(PRODUCTS_URL)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_list_response_is_paginated(self, staff_api_client, product):
        response = staff_api_client.get(PRODUCTS_URL)
        data = response.data["data"]
        assert "count" in data
        assert "results" in data
        assert isinstance(data["results"], list)

    def test_unauthenticated_cannot_list_products(self, api_client):
        response = api_client.get(PRODUCTS_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_filter_by_is_active_excludes_archived(
        self, staff_api_client, product, archived_product
    ):
        response = staff_api_client.get(PRODUCTS_URL, {"is_active": "true"})
        skus = [p["sku"] for p in response.data["data"]["results"]]
        assert product.sku in skus
        assert archived_product.sku not in skus

    def test_search_by_name_filters_results(
        self, staff_api_client, product, second_product
    ):
        response = staff_api_client.get(PRODUCTS_URL, {"search": "Phone"})
        skus = [p["sku"] for p in response.data["data"]["results"]]
        assert product.sku in skus
        assert second_product.sku not in skus

    def test_search_by_sku_filters_results(self, staff_api_client, product):
        response = staff_api_client.get(PRODUCTS_URL, {"search": product.sku})
        skus = [p["sku"] for p in response.data["data"]["results"]]
        assert product.sku in skus


@pytest.mark.django_db
class TestProductCreateAPI:
    """POST /api/v1/products/"""

    def _payload(self, category):
        return {
            "name": "New Widget",
            "sku": "WGT-NEW-001",
            "unit_price": "19.99",
            "cost_price": "10.00",
            "category_id": category.pk,
        }

    def test_manager_can_create_product(self, manager_api_client, category):
        response = manager_api_client.post(PRODUCTS_URL, self._payload(category))
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["success"] is True

    def test_admin_can_create_product(self, admin_api_client, category):
        response = admin_api_client.post(PRODUCTS_URL, self._payload(category))
        assert response.status_code == status.HTTP_201_CREATED

    def test_create_response_includes_inventory(self, manager_api_client, category):
        response = manager_api_client.post(PRODUCTS_URL, self._payload(category))
        assert "inventory" in response.data["data"]
        assert response.data["data"]["inventory"]["quantity_on_hand"] == 0

    def test_staff_cannot_create_product(self, staff_api_client, category):
        response = staff_api_client.post(PRODUCTS_URL, self._payload(category))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_cannot_create_product(self, api_client, category):
        response = api_client.post(PRODUCTS_URL, self._payload(category))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_duplicate_sku_returns_409(self, manager_api_client, category, product):
        payload = self._payload(category)
        payload["sku"] = product.sku
        response = manager_api_client.post(PRODUCTS_URL, payload)
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_invalid_sku_format_returns_400(self, manager_api_client, category):
        payload = self._payload(category)
        payload["sku"] = "invalid sku with spaces!"
        response = manager_api_client.post(PRODUCTS_URL, payload)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_missing_required_fields_returns_400(self, manager_api_client):
        response = manager_api_client.post(PRODUCTS_URL, {"name": "Incomplete"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_invalid_category_id_returns_400(self, manager_api_client, category):
        payload = self._payload(category)
        payload["category_id"] = 99999
        response = manager_api_client.post(PRODUCTS_URL, payload)
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestProductDetailAPI:
    """GET /PATCH /api/v1/products/<pk>/"""

    def test_authenticated_user_can_retrieve_product(self, staff_api_client, product):
        response = staff_api_client.get(product_url(product.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["sku"] == product.sku

    def test_detail_response_includes_nested_category(self, staff_api_client, product):
        response = staff_api_client.get(product_url(product.pk))
        assert response.data["data"]["category"]["name"] == "Electronics"

    def test_detail_response_includes_inventory_snapshot(self, staff_api_client, product):
        response = staff_api_client.get(product_url(product.pk))
        assert "inventory" in response.data["data"]
        assert "quantity_on_hand" in response.data["data"]["inventory"]

    def test_nonexistent_product_returns_404(self, staff_api_client):
        response = staff_api_client.get(product_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_unauthenticated_returns_401(self, api_client, product):
        response = api_client.get(product_url(product.pk))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_manager_can_update_product(self, manager_api_client, product):
        response = manager_api_client.patch(
            product_url(product.pk), {"name": "Updated Phone"}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["name"] == "Updated Phone"

    def test_staff_cannot_update_product(self, staff_api_client, product):
        response = staff_api_client.patch(
            product_url(product.pk), {"name": "Hacked"}
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_update_with_duplicate_sku_returns_409(
        self, manager_api_client, product, second_product
    ):
        response = manager_api_client.patch(
            product_url(product.pk), {"sku": second_product.sku}
        )
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_update_with_own_sku_returns_200(self, manager_api_client, product):
        response = manager_api_client.patch(
            product_url(product.pk), {"sku": product.sku}
        )
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestProductArchiveAPI:
    """POST /api/v1/products/<pk>/archive/"""

    def test_admin_can_archive_product(self, admin_api_client, product):
        response = admin_api_client.post(archive_url(product.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["is_active"] is False

    def test_manager_cannot_archive_product(self, manager_api_client, product):
        response = manager_api_client.post(archive_url(product.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_staff_cannot_archive_product(self, staff_api_client, product):
        response = staff_api_client.post(archive_url(product.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_archive_nonexistent_product_returns_404(self, admin_api_client):
        response = admin_api_client.post(archive_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND


# ===========================================================================
# Inventory
# ===========================================================================

@pytest.mark.django_db
class TestProductInventoryAPI:
    """GET /api/v1/products/<pk>/inventory/"""

    def test_authenticated_user_can_view_inventory(self, staff_api_client, product):
        response = staff_api_client.get(inventory_url(product.pk))
        assert response.status_code == status.HTTP_200_OK
        assert "quantity_on_hand" in response.data["data"]

    def test_unauthenticated_cannot_view_inventory(self, api_client, product):
        response = api_client.get(inventory_url(product.pk))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_nonexistent_product_returns_404(self, staff_api_client):
        response = staff_api_client.get(inventory_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestInventoryAdjustAPI:
    """POST /api/v1/products/<pk>/inventory/adjust/"""

    def test_manager_can_add_stock(self, manager_api_client, product):
        response = manager_api_client.post(
            adjust_url(product.pk),
            {"quantity_delta": 50, "reason": "Initial stock"},
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["quantity_on_hand"] == 50

    def test_manager_can_reduce_stock(self, manager_api_client, product):
        manager_api_client.post(
            adjust_url(product.pk), {"quantity_delta": 100, "reason": "Stock in"}
        )
        response = manager_api_client.post(
            adjust_url(product.pk), {"quantity_delta": -30, "reason": "Sale"}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["quantity_on_hand"] == 70

    def test_admin_can_adjust_stock(self, admin_api_client, product):
        response = admin_api_client.post(
            adjust_url(product.pk), {"quantity_delta": 10, "reason": "Test"}
        )
        assert response.status_code == status.HTTP_200_OK

    def test_staff_cannot_adjust_stock(self, staff_api_client, product):
        response = staff_api_client.post(
            adjust_url(product.pk), {"quantity_delta": 10, "reason": "Test"}
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_adjustment_causing_negative_stock_returns_400(
        self, manager_api_client, product
    ):
        response = manager_api_client.post(
            adjust_url(product.pk),
            {"quantity_delta": -999, "reason": "Over-sell"},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_zero_delta_returns_400(self, manager_api_client, product):
        response = manager_api_client.post(
            adjust_url(product.pk), {"quantity_delta": 0, "reason": "Noop"}
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_missing_reason_returns_400(self, manager_api_client, product):
        response = manager_api_client.post(
            adjust_url(product.pk), {"quantity_delta": 10}
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_unauthenticated_cannot_adjust_stock(self, api_client, product):
        response = api_client.post(
            adjust_url(product.pk), {"quantity_delta": 10, "reason": "Test"}
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestLowStockListAPI:
    """GET /api/v1/products/inventory/low-stock/"""

    def test_authenticated_user_can_view_low_stock(
        self, staff_api_client, low_stock_product
    ):
        response = staff_api_client.get(LOW_STOCK_URL)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_low_stock_response_includes_product_identifiers(
        self, staff_api_client, low_stock_product
    ):
        response = staff_api_client.get(LOW_STOCK_URL)
        item = response.data["data"][0]
        assert "product_id" in item
        assert "product_name" in item
        assert "product_sku" in item

    def test_low_stock_item_is_present_in_results(
        self, staff_api_client, low_stock_product
    ):
        response = staff_api_client.get(LOW_STOCK_URL)
        skus = [item["product_sku"] for item in response.data["data"]]
        assert low_stock_product.sku in skus

    def test_well_stocked_product_is_not_in_low_stock_list(
        self, staff_api_client, product
    ):
        # Ensure product is well above threshold before asserting.
        from products.models.inventory import InventoryRecord
        InventoryRecord.objects.filter(product=product).update(
            quantity_on_hand=100, reorder_threshold=10
        )
        response = staff_api_client.get(LOW_STOCK_URL)
        skus = [item["product_sku"] for item in response.data["data"]]
        assert product.sku not in skus

    def test_unauthenticated_cannot_view_low_stock(self, api_client):
        response = api_client.get(LOW_STOCK_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
