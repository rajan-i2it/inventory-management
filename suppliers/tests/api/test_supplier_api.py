"""
API tests for all suppliers endpoints.

Covers permission enforcement, response shape, status codes, and key
business rules for Supplier, Contact, and PurchaseOrder endpoints.
"""

import pytest
from decimal import Decimal
from rest_framework import status

from products.models.inventory import InventoryRecord
from common.constants.purchase_order_constants import PurchaseOrderStatus


# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------

SUPPLIERS_URL = "/api/v1/suppliers/"
ORDERS_URL = "/api/v1/suppliers/orders/"


def supplier_url(pk):           return f"/api/v1/suppliers/{pk}/"
def deactivate_url(pk):         return f"/api/v1/suppliers/{pk}/deactivate/"
def contacts_url(pk):           return f"/api/v1/suppliers/{pk}/contacts/"
def remove_contact_url(spk, cpk): return f"/api/v1/suppliers/{spk}/contacts/{cpk}/"
def set_primary_url(spk, cpk):  return f"/api/v1/suppliers/{spk}/contacts/{cpk}/set-primary/"
def order_url(pk):              return f"/api/v1/suppliers/orders/{pk}/"
def send_url(pk):               return f"/api/v1/suppliers/orders/{pk}/send/"
def receive_url(pk):            return f"/api/v1/suppliers/orders/{pk}/receive/"
def cancel_url(pk):             return f"/api/v1/suppliers/orders/{pk}/cancel/"


# ===========================================================================
# Supplier — list
# ===========================================================================

@pytest.mark.django_db
class TestSupplierListAPI:
    """GET /api/v1/suppliers/"""

    def test_authenticated_user_can_list_suppliers(self, staff_api_client, supplier):
        response = staff_api_client.get(SUPPLIERS_URL)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_list_response_is_paginated(self, staff_api_client, supplier):
        response = staff_api_client.get(SUPPLIERS_URL)
        data = response.data["data"]
        assert "count" in data
        assert "results" in data
        assert isinstance(data["results"], list)

    def test_list_returns_supplier_fields(self, staff_api_client, supplier):
        response = staff_api_client.get(SUPPLIERS_URL)
        result = response.data["data"]["results"][0]
        assert "id" in result
        assert "name" in result
        assert "email" in result
        assert "is_active" in result

    def test_unauthenticated_cannot_list_suppliers(self, api_client):
        response = api_client.get(SUPPLIERS_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_filter_active_suppliers_only(self, staff_api_client, supplier, inactive_supplier):
        response = staff_api_client.get(SUPPLIERS_URL, {"is_active": "true"})
        names = [s["name"] for s in response.data["data"]["results"]]
        assert supplier.name in names
        assert inactive_supplier.name not in names

    def test_search_by_name_filters_results(self, staff_api_client, supplier, second_supplier):
        response = staff_api_client.get(SUPPLIERS_URL, {"search": "Acme"})
        names = [s["name"] for s in response.data["data"]["results"]]
        assert supplier.name in names
        assert second_supplier.name not in names


# ===========================================================================
# Supplier — create
# ===========================================================================

@pytest.mark.django_db
class TestSupplierCreateAPI:
    """POST /api/v1/suppliers/"""

    VALID_PAYLOAD = {"name": "New Vendor", "email": "vendor@new.com"}

    def test_manager_can_create_supplier(self, manager_api_client):
        response = manager_api_client.post(SUPPLIERS_URL, self.VALID_PAYLOAD)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["success"] is True

    def test_admin_can_create_supplier(self, admin_api_client):
        response = admin_api_client.post(SUPPLIERS_URL, self.VALID_PAYLOAD)
        assert response.status_code == status.HTTP_201_CREATED

    def test_create_response_includes_supplier_data(self, manager_api_client):
        response = manager_api_client.post(SUPPLIERS_URL, self.VALID_PAYLOAD)
        assert response.data["data"]["name"] == "New Vendor"
        assert "id" in response.data["data"]

    def test_create_response_includes_empty_contacts_list(self, manager_api_client):
        response = manager_api_client.post(SUPPLIERS_URL, self.VALID_PAYLOAD)
        assert response.data["data"]["contacts"] == []

    def test_staff_cannot_create_supplier(self, staff_api_client):
        response = staff_api_client.post(SUPPLIERS_URL, self.VALID_PAYLOAD)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_cannot_create_supplier(self, api_client):
        response = api_client.post(SUPPLIERS_URL, self.VALID_PAYLOAD)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_missing_name_returns_400(self, manager_api_client):
        response = manager_api_client.post(SUPPLIERS_URL, {"email": "noname@vendor.com"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_duplicate_name_returns_409(self, manager_api_client, supplier):
        response = manager_api_client.post(SUPPLIERS_URL, {"name": supplier.name})
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_duplicate_email_returns_409(self, manager_api_client, supplier):
        response = manager_api_client.post(SUPPLIERS_URL, {
            "name": "Unique Name",
            "email": supplier.email,
        })
        assert response.status_code == status.HTTP_409_CONFLICT


# ===========================================================================
# Supplier — retrieve / update
# ===========================================================================

@pytest.mark.django_db
class TestSupplierDetailAPI:
    """GET / PATCH /api/v1/suppliers/<pk>/"""

    def test_authenticated_user_can_retrieve_supplier(self, staff_api_client, supplier):
        response = staff_api_client.get(supplier_url(supplier.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["name"] == supplier.name

    def test_retrieve_response_includes_nested_contacts(
        self, staff_api_client, supplier, supplier_contact
    ):
        response = staff_api_client.get(supplier_url(supplier.pk))
        assert "contacts" in response.data["data"]
        assert len(response.data["data"]["contacts"]) == 1

    def test_nonexistent_supplier_returns_404(self, staff_api_client):
        response = staff_api_client.get(supplier_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_manager_can_update_supplier(self, manager_api_client, supplier):
        response = manager_api_client.patch(
            supplier_url(supplier.pk), {"name": "Acme Global"}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["name"] == "Acme Global"

    def test_staff_cannot_update_supplier(self, staff_api_client, supplier):
        response = staff_api_client.patch(supplier_url(supplier.pk), {"name": "Hacked"})
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_update_with_duplicate_name_returns_409(
        self, manager_api_client, supplier, second_supplier
    ):
        response = manager_api_client.patch(
            supplier_url(supplier.pk), {"name": second_supplier.name}
        )
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_put_is_not_allowed(self, manager_api_client, supplier):
        response = manager_api_client.put(supplier_url(supplier.pk), {"name": "PUT Test"})
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    def test_delete_is_not_allowed(self, manager_api_client, supplier):
        response = manager_api_client.delete(supplier_url(supplier.pk))
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED


# ===========================================================================
# Supplier — deactivate
# ===========================================================================

@pytest.mark.django_db
class TestSupplierDeactivateAPI:
    """POST /api/v1/suppliers/<pk>/deactivate/"""

    def test_manager_can_deactivate_supplier(self, manager_api_client, supplier):
        response = manager_api_client.post(deactivate_url(supplier.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["is_active"] is False

    def test_admin_can_deactivate_supplier(self, admin_api_client, supplier):
        response = admin_api_client.post(deactivate_url(supplier.pk))
        assert response.status_code == status.HTTP_200_OK

    def test_staff_cannot_deactivate_supplier(self, staff_api_client, supplier):
        response = staff_api_client.post(deactivate_url(supplier.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_deactivate_nonexistent_supplier_returns_404(self, manager_api_client):
        response = manager_api_client.post(deactivate_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_deactivate_persists_is_active_false(self, manager_api_client, supplier):
        manager_api_client.post(deactivate_url(supplier.pk))
        supplier.refresh_from_db()
        assert supplier.is_active is False


# ===========================================================================
# Supplier contacts
# ===========================================================================

@pytest.mark.django_db
class TestSupplierContactAPI:
    """Contact list, add, remove, and set-primary endpoints."""

    def test_authenticated_can_list_contacts(
        self, staff_api_client, supplier, supplier_contact
    ):
        response = staff_api_client.get(contacts_url(supplier.pk))
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["data"]) == 1

    def test_list_contacts_includes_full_name(
        self, staff_api_client, supplier, supplier_contact
    ):
        response = staff_api_client.get(contacts_url(supplier.pk))
        assert "full_name" in response.data["data"][0]

    def test_list_contacts_for_nonexistent_supplier_returns_404(self, staff_api_client):
        response = staff_api_client.get(contacts_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_manager_can_add_contact(self, manager_api_client, supplier):
        response = manager_api_client.post(contacts_url(supplier.pk), {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@acme.com",
        })
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["data"]["first_name"] == "John"

    def test_staff_cannot_add_contact(self, staff_api_client, supplier):
        response = staff_api_client.post(contacts_url(supplier.pk), {
            "first_name": "Jane",
            "last_name": "Doe",
        })
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_add_contact_missing_required_fields_returns_400(self, manager_api_client, supplier):
        response = manager_api_client.post(contacts_url(supplier.pk), {"email": "no@name.com"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_manager_can_remove_contact(
        self, manager_api_client, supplier, supplier_contact
    ):
        response = manager_api_client.delete(
            remove_contact_url(supplier.pk, supplier_contact.pk)
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_staff_cannot_remove_contact(
        self, staff_api_client, supplier, supplier_contact
    ):
        response = staff_api_client.delete(
            remove_contact_url(supplier.pk, supplier_contact.pk)
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_manager_can_set_primary_contact(
        self, manager_api_client, supplier, second_contact
    ):
        response = manager_api_client.post(
            set_primary_url(supplier.pk, second_contact.pk)
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["is_primary"] is True

    def test_set_primary_demotes_previous_primary(
        self, manager_api_client, supplier, supplier_contact, second_contact
    ):
        manager_api_client.post(set_primary_url(supplier.pk, second_contact.pk))
        supplier_contact.refresh_from_db()
        assert supplier_contact.is_primary is False

    def test_staff_cannot_set_primary_contact(
        self, staff_api_client, supplier, second_contact
    ):
        response = staff_api_client.post(
            set_primary_url(supplier.pk, second_contact.pk)
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ===========================================================================
# Purchase Orders — list
# ===========================================================================

@pytest.mark.django_db
class TestPurchaseOrderListAPI:
    """GET /api/v1/suppliers/orders/"""

    def test_authenticated_user_can_list_orders(self, staff_api_client, draft_order):
        response = staff_api_client.get(ORDERS_URL)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    def test_list_response_is_paginated(self, staff_api_client, draft_order):
        response = staff_api_client.get(ORDERS_URL)
        data = response.data["data"]
        assert "count" in data
        assert "results" in data

    def test_list_returns_order_fields(self, staff_api_client, draft_order):
        response = staff_api_client.get(ORDERS_URL)
        result = response.data["data"]["results"][0]
        assert "order_number" in result
        assert "status" in result
        assert "supplier_name" in result

    def test_unauthenticated_cannot_list_orders(self, api_client):
        response = api_client.get(ORDERS_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_filter_by_status_returns_correct_orders(
        self, staff_api_client, draft_order, sent_order
    ):
        response = staff_api_client.get(ORDERS_URL, {"status": PurchaseOrderStatus.SENT})
        numbers = [o["order_number"] for o in response.data["data"]["results"]]
        assert sent_order.order_number in numbers
        assert draft_order.order_number not in numbers


# ===========================================================================
# Purchase Orders — create
# ===========================================================================

@pytest.mark.django_db
class TestPurchaseOrderCreateAPI:
    """POST /api/v1/suppliers/orders/"""

    def _payload(self, supplier, product):
        return {
            "supplier_id": supplier.pk,
            "notes": "Test order.",
            "items": [
                {"product_id": product.pk, "quantity_ordered": 10, "unit_cost": "50.00"}
            ],
        }

    def test_manager_can_create_order(self, manager_api_client, supplier, product):
        response = manager_api_client.post(ORDERS_URL, self._payload(supplier, product), format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["success"] is True

    def test_create_response_includes_order_number(self, manager_api_client, supplier, product):
        response = manager_api_client.post(ORDERS_URL, self._payload(supplier, product), format="json")
        assert response.data["data"]["order_number"].startswith("PO-")

    def test_create_response_includes_nested_items(self, manager_api_client, supplier, product):
        response = manager_api_client.post(ORDERS_URL, self._payload(supplier, product), format="json")
        assert len(response.data["data"]["items"]) == 1
        assert response.data["data"]["items"][0]["quantity_ordered"] == 10

    def test_create_response_status_is_draft(self, manager_api_client, supplier, product):
        response = manager_api_client.post(ORDERS_URL, self._payload(supplier, product), format="json")
        assert response.data["data"]["status"] == PurchaseOrderStatus.DRAFT

    def test_staff_cannot_create_order(self, staff_api_client, supplier, product):
        response = staff_api_client.post(ORDERS_URL, self._payload(supplier, product), format="json")
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_cannot_create_order(self, api_client, supplier, product):
        response = api_client.post(ORDERS_URL, self._payload(supplier, product), format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_empty_items_list_returns_400(self, manager_api_client, supplier):
        response = manager_api_client.post(ORDERS_URL, {
            "supplier_id": supplier.pk,
            "items": [],
        }, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_invalid_product_id_returns_400(self, manager_api_client, supplier):
        response = manager_api_client.post(ORDERS_URL, {
            "supplier_id": supplier.pk,
            "items": [{"product_id": 99999, "quantity_ordered": 1, "unit_cost": "10.00"}],
        }, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_archived_product_returns_400(self, manager_api_client, supplier, archived_product):
        response = manager_api_client.post(ORDERS_URL, {
            "supplier_id": supplier.pk,
            "items": [{"product_id": archived_product.pk, "quantity_ordered": 1, "unit_cost": "10.00"}],
        }, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_duplicate_products_in_items_returns_400(self, manager_api_client, supplier, product):
        response = manager_api_client.post(ORDERS_URL, {
            "supplier_id": supplier.pk,
            "items": [
                {"product_id": product.pk, "quantity_ordered": 5, "unit_cost": "10.00"},
                {"product_id": product.pk, "quantity_ordered": 5, "unit_cost": "10.00"},
            ],
        }, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_missing_items_field_returns_400(self, manager_api_client, supplier):
        response = manager_api_client.post(ORDERS_URL, {"supplier_id": supplier.pk}, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ===========================================================================
# Purchase Orders — retrieve / update
# ===========================================================================

@pytest.mark.django_db
class TestPurchaseOrderDetailAPI:
    """GET / PATCH /api/v1/suppliers/orders/<pk>/"""

    def test_authenticated_can_retrieve_order(self, staff_api_client, draft_order):
        response = staff_api_client.get(order_url(draft_order.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["order_number"] == draft_order.order_number

    def test_retrieve_response_includes_nested_items(self, staff_api_client, draft_order):
        response = staff_api_client.get(order_url(draft_order.pk))
        assert "items" in response.data["data"]
        assert len(response.data["data"]["items"]) == 1

    def test_items_include_product_identifiers(self, staff_api_client, draft_order):
        response = staff_api_client.get(order_url(draft_order.pk))
        item = response.data["data"]["items"][0]
        assert "product_id" in item
        assert "product_sku" in item
        assert "line_total" in item

    def test_nonexistent_order_returns_404(self, staff_api_client):
        response = staff_api_client.get(order_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_manager_can_update_draft_order(self, manager_api_client, draft_order):
        response = manager_api_client.patch(
            order_url(draft_order.pk), {"notes": "Updated notes."}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["notes"] == "Updated notes."

    def test_update_sent_order_returns_400(self, manager_api_client, sent_order):
        response = manager_api_client.patch(
            order_url(sent_order.pk), {"notes": "Attempt."}, format="json"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_staff_cannot_update_order(self, staff_api_client, draft_order):
        response = staff_api_client.patch(
            order_url(draft_order.pk), {"notes": "Hack."}, format="json"
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_put_is_not_allowed(self, manager_api_client, draft_order):
        response = manager_api_client.put(order_url(draft_order.pk), {})
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    def test_delete_is_not_allowed(self, manager_api_client, draft_order):
        response = manager_api_client.delete(order_url(draft_order.pk))
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED


# ===========================================================================
# Purchase Orders — lifecycle transitions
# ===========================================================================

@pytest.mark.django_db
class TestPurchaseOrderSendAPI:
    """POST /api/v1/suppliers/orders/<pk>/send/"""

    def test_manager_can_send_draft_order(self, manager_api_client, draft_order):
        response = manager_api_client.post(send_url(draft_order.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["status"] == PurchaseOrderStatus.SENT

    def test_send_persists_status_to_database(self, manager_api_client, draft_order):
        manager_api_client.post(send_url(draft_order.pk))
        draft_order.refresh_from_db()
        assert draft_order.status == PurchaseOrderStatus.SENT

    def test_staff_cannot_send_order(self, staff_api_client, draft_order):
        response = staff_api_client.post(send_url(draft_order.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_send_already_sent_order_returns_400(self, manager_api_client, sent_order):
        response = manager_api_client.post(send_url(sent_order.pk))
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_send_nonexistent_order_returns_404(self, manager_api_client):
        response = manager_api_client.post(send_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestPurchaseOrderReceiveAPI:
    """POST /api/v1/suppliers/orders/<pk>/receive/"""

    def test_manager_can_receive_sent_order(self, manager_api_client, sent_order):
        response = manager_api_client.post(receive_url(sent_order.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["status"] == PurchaseOrderStatus.RECEIVED

    def test_receive_increments_inventory(self, manager_api_client, sent_order, product):
        initial_qty = InventoryRecord.objects.get(product=product).quantity_on_hand
        item = sent_order.items.first()
        manager_api_client.post(receive_url(sent_order.pk))
        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == initial_qty + item.quantity_ordered

    def test_receive_draft_order_returns_400(self, manager_api_client, draft_order):
        response = manager_api_client.post(receive_url(draft_order.pk))
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_staff_cannot_receive_order(self, staff_api_client, sent_order):
        response = staff_api_client.post(receive_url(sent_order.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_receive_nonexistent_order_returns_404(self, manager_api_client):
        response = manager_api_client.post(receive_url(99999))
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestPurchaseOrderCancelAPI:
    """POST /api/v1/suppliers/orders/<pk>/cancel/"""

    def test_manager_can_cancel_draft_order(self, manager_api_client, draft_order):
        response = manager_api_client.post(cancel_url(draft_order.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["status"] == PurchaseOrderStatus.CANCELLED

    def test_manager_can_cancel_sent_order(self, manager_api_client, sent_order):
        response = manager_api_client.post(cancel_url(sent_order.pk))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["status"] == PurchaseOrderStatus.CANCELLED

    def test_cancel_received_order_returns_400(self, manager_api_client, received_order):
        response = manager_api_client.post(cancel_url(received_order.pk))
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_staff_cannot_cancel_order(self, staff_api_client, draft_order):
        response = staff_api_client.post(cancel_url(draft_order.pk))
        assert response.status_code == status.HTTP_403_FORBIDDEN
