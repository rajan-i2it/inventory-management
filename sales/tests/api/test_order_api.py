"""
API tests for all sales order endpoints.

Covers permission enforcement, response shape, status codes, and key
business rules for every route exposed by SalesOrderViewSet.

Prerequisites:
  - "sales" must be in INSTALLED_APPS
  - /api/v1/sales/ must be mounted in config/urls.py
"""

import pytest
from rest_framework import status
from products.models.inventory import InventoryRecord

# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------

ORDERS_URL = "/api/v1/sales/orders/"


def order_url(pk):    return f"/api/v1/sales/orders/{pk}/"
def confirm_url(pk):  return f"/api/v1/sales/orders/{pk}/confirm/"
def fulfil_url(pk):   return f"/api/v1/sales/orders/{pk}/fulfil/"
def cancel_url(pk):   return f"/api/v1/sales/orders/{pk}/cancel/"
def items_url(pk):    return f"/api/v1/sales/orders/{pk}/items/"


# ===========================================================================
# Order list
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderListAPI:
    """GET /api/v1/sales/orders/"""

    def test_authenticated_user_can_list_orders(self, staff_api_client, draft_order):
        response = staff_api_client.get(ORDERS_URL)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_list_response_is_paginated(self, staff_api_client, draft_order):
        response = staff_api_client.get(ORDERS_URL)
        data = response.data["data"]
        assert "count" in data
        assert "results" in data
        assert isinstance(data["results"], list)

    def test_list_results_include_order_fields(self, staff_api_client, draft_order):
        response = staff_api_client.get(ORDERS_URL)
        result = response.data["data"]["results"][0]
        assert "order_number" in result
        assert "status" in result
        assert "total_amount" in result

    def test_unauthenticated_cannot_list_orders(self, api_client):
        response = api_client.get(ORDERS_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_filter_by_draft_status(
        self, staff_api_client, draft_order, confirmed_order
    ):
        response = staff_api_client.get(ORDERS_URL, {"status": "DRAFT"})
        numbers = [o["order_number"] for o in response.data["data"]["results"]]
        assert draft_order.order_number in numbers
        assert confirmed_order.order_number not in numbers

    def test_filter_by_confirmed_status(
        self, staff_api_client, draft_order, confirmed_order
    ):
        response = staff_api_client.get(ORDERS_URL, {"status": "CONFIRMED"})
        numbers = [o["order_number"] for o in response.data["data"]["results"]]
        assert confirmed_order.order_number in numbers
        assert draft_order.order_number not in numbers

    def test_search_by_order_number(self, staff_api_client, draft_order, confirmed_order):
        response = staff_api_client.get(ORDERS_URL, {"search": draft_order.order_number})
        numbers = [o["order_number"] for o in response.data["data"]["results"]]
        assert draft_order.order_number in numbers
        assert confirmed_order.order_number not in numbers


# ===========================================================================
# Order create
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderCreateAPI:
    """POST /api/v1/sales/orders/"""

    def _payload(self, product, qty=1):
        return {"notes": "API test order", "items": [{"product_id": product.pk, "quantity": qty}]}

    def test_manager_can_create_order(self, manager_api_client, product):
        response = manager_api_client.post(ORDERS_URL, self._payload(product), format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["success"] is True

    def test_admin_can_create_order(self, admin_api_client, product):
        response = admin_api_client.post(ORDERS_URL, self._payload(product), format="json")
        assert response.status_code == status.HTTP_201_CREATED

    def test_created_order_status_is_draft(self, manager_api_client, product):
        response = manager_api_client.post(ORDERS_URL, self._payload(product), format="json")
        assert response.data["data"]["status"] == "DRAFT"

    def test_created_order_has_order_number(self, manager_api_client, product):
        response = manager_api_client.post(ORDERS_URL, self._payload(product), format="json")
        assert response.data["data"]["order_number"].startswith("ORD-")

    def test_created_response_includes_nested_items(self, manager_api_client, product):
        response = manager_api_client.post(ORDERS_URL, self._payload(product, qty=3), format="json")
        assert len(response.data["data"]["items"]) == 1
        item = response.data["data"]["items"][0]
        assert "product_id" in item
        assert "quantity" in item
        assert "unit_price" in item
        assert "subtotal" in item

    def test_staff_cannot_create_order(self, staff_api_client, product):
        response = staff_api_client.post(ORDERS_URL, self._payload(product), format="json")
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_cannot_create_order(self, api_client, product):
        response = api_client.post(ORDERS_URL, self._payload(product), format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_empty_items_list_returns_400(self, manager_api_client):
        response = manager_api_client.post(
            ORDERS_URL, {"notes": "no items", "items": []}, format="json"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_missing_items_field_returns_400(self, manager_api_client):
        response = manager_api_client.post(
            ORDERS_URL, {"notes": "no items"}, format="json"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_duplicate_products_in_items_returns_400(self, manager_api_client, product):
        payload = {
            "notes": "",
            "items": [
                {"product_id": product.pk, "quantity": 1},
                {"product_id": product.pk, "quantity": 2},
            ],
        }
        response = manager_api_client.post(ORDERS_URL, payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_archived_product_returns_400(self, manager_api_client, archived_product):
        payload = {"notes": "", "items": [{"product_id": archived_product.pk, "quantity": 1}]}
        response = manager_api_client.post(ORDERS_URL, payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_nonexistent_product_returns_400(self, manager_api_client):
        payload = {"notes": "", "items": [{"product_id": 99999, "quantity": 1}]}
        response = manager_api_client.post(ORDERS_URL, payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_zero_quantity_returns_400(self, manager_api_client, product):
        payload = {"notes": "", "items": [{"product_id": product.pk, "quantity": 0}]}
        response = manager_api_client.post(ORDERS_URL, payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ===========================================================================
# Order retrieve
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderRetrieveAPI:
    """GET /api/v1/sales/orders/<pk>/"""

    def test_authenticated_user_can_retrieve_order(self, staff_api_client, draft_order):
        response = staff_api_client.get(order_url(draft_order.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["order_number"] == draft_order.order_number

    def test_retrieve_response_includes_nested_items(self, staff_api_client, draft_order):
        response = staff_api_client.get(order_url(draft_order.pk))
        items = response.data["data"]["items"]
        assert len(items) == 1
        assert "product_name" in items[0]
        assert "unit_price" in items[0]
        assert "subtotal" in items[0]

    def test_retrieve_response_includes_lifecycle_timestamps(
        self, staff_api_client, confirmed_order
    ):
        response = staff_api_client.get(order_url(confirmed_order.pk))
        data = response.data["data"]
        assert "confirmed_at" in data
        assert "fulfilled_at" in data
        assert "cancelled_at" in data
        assert data["confirmed_at"] is not None

    def test_nonexistent_order_returns_404(self, staff_api_client):
        response = staff_api_client.get(order_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_unauthenticated_returns_401(self, api_client, draft_order):
        response = api_client.get(order_url(draft_order.pk))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ===========================================================================
# Order confirm
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderConfirmAPI:
    """POST /api/v1/sales/orders/<pk>/confirm/"""

    def test_manager_can_confirm_draft_order(self, manager_api_client, draft_order):
        response = manager_api_client.post(confirm_url(draft_order.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_admin_can_confirm_draft_order(self, admin_api_client, draft_order):
        response = admin_api_client.post(confirm_url(draft_order.pk))
        assert response.status_code == status.HTTP_200_OK

    def test_confirmed_response_status_is_confirmed(
        self, manager_api_client, draft_order
    ):
        response = manager_api_client.post(confirm_url(draft_order.pk))
        assert response.data["data"]["status"] == "CONFIRMED"

    def test_confirmed_response_has_confirmed_at(self, manager_api_client, draft_order):
        response = manager_api_client.post(confirm_url(draft_order.pk))
        assert response.data["data"]["confirmed_at"] is not None

    def test_staff_cannot_confirm_order(self, staff_api_client, draft_order):
        response = staff_api_client.post(confirm_url(draft_order.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_cannot_confirm_order(self, api_client, draft_order):
        response = api_client.post(confirm_url(draft_order.pk))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_confirm_already_confirmed_order_returns_400(
        self, manager_api_client, confirmed_order
    ):
        response = manager_api_client.post(confirm_url(confirmed_order.pk))
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_confirm_cancelled_order_returns_400(
        self, manager_api_client, cancelled_order
    ):
        response = manager_api_client.post(confirm_url(cancelled_order.pk))
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_confirm_nonexistent_order_returns_404(self, manager_api_client):
        response = manager_api_client.post(confirm_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND


# ===========================================================================
# Order fulfil
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderFulfilAPI:
    """POST /api/v1/sales/orders/<pk>/fulfil/"""

    def test_manager_can_fulfil_confirmed_order(
        self, manager_api_client, confirmed_order
    ):
        response = manager_api_client.post(fulfil_url(confirmed_order.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_admin_can_fulfil_confirmed_order(self, admin_api_client, confirmed_order):
        response = admin_api_client.post(fulfil_url(confirmed_order.pk))
        assert response.status_code == status.HTTP_200_OK

    def test_fulfilled_response_status_is_fulfilled(
        self, manager_api_client, confirmed_order
    ):
        response = manager_api_client.post(fulfil_url(confirmed_order.pk))
        assert response.data["data"]["status"] == "FULFILLED"

    def test_fulfilled_response_has_fulfilled_at(
        self, manager_api_client, confirmed_order
    ):
        response = manager_api_client.post(fulfil_url(confirmed_order.pk))
        assert response.data["data"]["fulfilled_at"] is not None

    def test_fulfil_decrements_inventory(
        self, manager_api_client, confirmed_order, product_with_stock
    ):
        # confirmed_order has qty=5, product_with_stock has 100 units
        manager_api_client.post(fulfil_url(confirmed_order.pk))
        record = InventoryRecord.objects.get(product=product_with_stock)
        assert record.quantity_on_hand == 95

    def test_staff_cannot_fulfil_order(self, staff_api_client, confirmed_order):
        response = staff_api_client.post(fulfil_url(confirmed_order.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_cannot_fulfil_order(self, api_client, confirmed_order):
        response = api_client.post(fulfil_url(confirmed_order.pk))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_fulfil_draft_order_returns_400(self, manager_api_client, draft_order):
        response = manager_api_client.post(fulfil_url(draft_order.pk))
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_fulfil_insufficient_stock_returns_400(
        self, manager_api_client, admin_user, product
    ):
        # product has 0 stock — fulfil must return 400
        from decimal import Decimal
        from django.utils.timezone import now as tz_now
        from sales.models.order import SalesOrder
        from sales.models.order_item import OrderItem
        from common.constants.order_constants import OrderStatus
        o = SalesOrder.objects.create(
            order_number="ORD-API-INS-001",
            created_by=admin_user,
            status=OrderStatus.CONFIRMED,
            total_amount=Decimal("100.00"),
            confirmed_at=tz_now(),
        )
        OrderItem.objects.create(
            order=o, product=product, quantity=1, unit_price=product.unit_price
        )
        response = manager_api_client.post(fulfil_url(o.pk))
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_fulfil_nonexistent_order_returns_404(self, manager_api_client):
        response = manager_api_client.post(fulfil_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND


# ===========================================================================
# Order cancel
# ===========================================================================

@pytest.mark.django_db
class TestSalesOrderCancelAPI:
    """POST /api/v1/sales/orders/<pk>/cancel/"""

    def test_manager_can_cancel_draft_order(self, manager_api_client, draft_order):
        response = manager_api_client.post(cancel_url(draft_order.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_manager_can_cancel_confirmed_order(
        self, manager_api_client, confirmed_order
    ):
        response = manager_api_client.post(cancel_url(confirmed_order.pk))
        assert response.status_code == status.HTTP_200_OK

    def test_admin_can_cancel_draft_order(self, admin_api_client, draft_order):
        response = admin_api_client.post(cancel_url(draft_order.pk))
        assert response.status_code == status.HTTP_200_OK

    def test_cancelled_response_status_is_cancelled(
        self, manager_api_client, draft_order
    ):
        response = manager_api_client.post(cancel_url(draft_order.pk))
        assert response.data["data"]["status"] == "CANCELLED"

    def test_cancelled_response_has_cancelled_at(
        self, manager_api_client, draft_order
    ):
        response = manager_api_client.post(cancel_url(draft_order.pk))
        assert response.data["data"]["cancelled_at"] is not None

    def test_staff_cannot_cancel_order(self, staff_api_client, draft_order):
        response = staff_api_client.post(cancel_url(draft_order.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_cannot_cancel_order(self, api_client, draft_order):
        response = api_client.post(cancel_url(draft_order.pk))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_cancel_fulfilled_order_returns_400(
        self, manager_api_client, fulfilled_order
    ):
        response = manager_api_client.post(cancel_url(fulfilled_order.pk))
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_cancel_already_cancelled_returns_400(
        self, manager_api_client, cancelled_order
    ):
        response = manager_api_client.post(cancel_url(cancelled_order.pk))
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_cancel_nonexistent_order_returns_404(self, manager_api_client):
        response = manager_api_client.post(cancel_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND


# ===========================================================================
# Order items
# ===========================================================================

@pytest.mark.django_db
class TestOrderItemsAPI:
    """GET /api/v1/sales/orders/<pk>/items/"""

    def test_authenticated_user_can_list_items(self, staff_api_client, draft_order):
        response = staff_api_client.get(items_url(draft_order.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_items_response_is_a_list(self, staff_api_client, draft_order):
        response = staff_api_client.get(items_url(draft_order.pk))
        assert isinstance(response.data["data"], list)
        assert len(response.data["data"]) == 1

    def test_items_response_includes_product_details(
        self, staff_api_client, draft_order
    ):
        response = staff_api_client.get(items_url(draft_order.pk))
        item = response.data["data"][0]
        assert "product_id" in item
        assert "product_name" in item
        assert "product_sku" in item

    def test_items_response_includes_subtotal(self, staff_api_client, draft_order):
        # draft_order: qty=2, unit_price=$100 → subtotal=$200
        response = staff_api_client.get(items_url(draft_order.pk))
        item = response.data["data"][0]
        assert "subtotal" in item
        assert float(item["subtotal"]) == 200.00

    def test_nonexistent_order_returns_404(self, staff_api_client):
        response = staff_api_client.get(items_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_unauthenticated_returns_401(self, api_client, draft_order):
        response = api_client.get(items_url(draft_order.pk))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ===========================================================================
# Disabled HTTP methods
# ===========================================================================

@pytest.mark.django_db
class TestDisabledMethodsAPI:
    """PUT, PATCH, DELETE must return 405 for sales orders."""

    def test_put_returns_405(self, manager_api_client, draft_order):
        response = manager_api_client.put(order_url(draft_order.pk), {})
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    def test_patch_returns_405(self, manager_api_client, draft_order):
        response = manager_api_client.patch(order_url(draft_order.pk), {})
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    def test_delete_returns_405(self, manager_api_client, draft_order):
        response = manager_api_client.delete(order_url(draft_order.pk))
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
