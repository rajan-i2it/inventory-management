"""
Shared pytest fixtures for all suppliers tests.

Fixtures are automatically discovered by pytest for every test file
under suppliers/tests/ (including subdirectories).
"""

import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models.role import Role
from accounts.models.user import User
from products.models.category import Category
from products.models.product import Product
from suppliers.models.supplier import Supplier
from suppliers.models.contact import SupplierContact
from suppliers.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from common.constants.purchase_order_constants import PurchaseOrderStatus


# ---------------------------------------------------------------------------
# Role fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_role():
    return Role.objects.create(name="Admin", description="Full system access.")


@pytest.fixture
def manager_role():
    return Role.objects.create(name="Manager", description="Supplier and inventory management.")


@pytest.fixture
def staff_role():
    return Role.objects.create(name="Staff", description="Read-only access.")


# ---------------------------------------------------------------------------
# User fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_user(admin_role):
    return User.objects.create_user(
        email="admin@example.com",
        password="AdminPass1!",
        first_name="Alice",
        last_name="Admin",
        role=admin_role,
        is_staff=True,
    )


@pytest.fixture
def manager_user(manager_role):
    return User.objects.create_user(
        email="manager@example.com",
        password="ManagerPass1!",
        first_name="Bob",
        last_name="Manager",
        role=manager_role,
    )


@pytest.fixture
def staff_user(staff_role):
    return User.objects.create_user(
        email="staff@example.com",
        password="StaffPass1!",
        first_name="Carol",
        last_name="Staff",
        role=staff_role,
    )


# ---------------------------------------------------------------------------
# API client fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def api_client():
    """Unauthenticated DRF test client."""
    return APIClient()


@pytest.fixture
def admin_api_client(admin_user):
    client = APIClient()
    token = RefreshToken.for_user(admin_user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(token)}")
    return client


@pytest.fixture
def manager_api_client(manager_user):
    client = APIClient()
    token = RefreshToken.for_user(manager_user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(token)}")
    return client


@pytest.fixture
def staff_api_client(staff_user):
    client = APIClient()
    token = RefreshToken.for_user(staff_user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(token)}")
    return client


# ---------------------------------------------------------------------------
# Product / category fixtures (needed for purchase order line items)
#
# Created directly via ORM — decoupled from service logic under test.
# The post_save signal fires, so InventoryRecord is created automatically.
# ---------------------------------------------------------------------------

@pytest.fixture
def category():
    return Category.objects.create(
        name="Electronics",
        slug="electronics",
        is_active=True,
    )


@pytest.fixture
def product(category):
    return Product.objects.create(
        name="Test Widget",
        sku="WGT-001",
        category=category,
        unit_price=Decimal("99.99"),
        cost_price=Decimal("60.00"),
        is_active=True,
    )


@pytest.fixture
def second_product(category):
    return Product.objects.create(
        name="Test Gadget",
        sku="GDG-001",
        category=category,
        unit_price=Decimal("49.99"),
        cost_price=Decimal("30.00"),
        is_active=True,
    )


@pytest.fixture
def archived_product(category):
    return Product.objects.create(
        name="Old Model",
        sku="OLD-001",
        category=category,
        unit_price=Decimal("9.99"),
        cost_price=Decimal("5.00"),
        is_active=False,
    )


# ---------------------------------------------------------------------------
# Supplier fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def supplier():
    return Supplier.objects.create(
        name="Acme Corp",
        email="contact@acme.com",
        phone="+1-555-0100",
        is_active=True,
    )


@pytest.fixture
def second_supplier():
    return Supplier.objects.create(
        name="Globex Inc",
        email="info@globex.com",
        phone="+1-555-0200",
        is_active=True,
    )


@pytest.fixture
def inactive_supplier():
    return Supplier.objects.create(
        name="Defunct LLC",
        email="old@defunct.com",
        is_active=False,
    )


# ---------------------------------------------------------------------------
# Contact fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def supplier_contact(supplier):
    return SupplierContact.objects.create(
        supplier=supplier,
        first_name="John",
        last_name="Doe",
        email="john.doe@acme.com",
        phone="+1-555-0101",
        is_primary=True,
    )


@pytest.fixture
def second_contact(supplier):
    return SupplierContact.objects.create(
        supplier=supplier,
        first_name="Jane",
        last_name="Smith",
        email="jane.smith@acme.com",
        phone="+1-555-0102",
        is_primary=False,
    )


# ---------------------------------------------------------------------------
# Purchase order fixtures
#
# Items are added directly via ORM so order fixtures stay decoupled
# from the service layer under test.
# ---------------------------------------------------------------------------

@pytest.fixture
def draft_order(supplier, product):
    order = PurchaseOrder.objects.create(
        order_number="PO-TEST-0001",
        supplier=supplier,
        status=PurchaseOrderStatus.DRAFT,
        notes="Test draft order.",
    )
    PurchaseOrderItem.objects.create(
        order=order,
        product=product,
        quantity_ordered=20,
        unit_cost=Decimal("60.00"),
    )
    return order


@pytest.fixture
def sent_order(supplier, product):
    order = PurchaseOrder.objects.create(
        order_number="PO-TEST-0002",
        supplier=supplier,
        status=PurchaseOrderStatus.SENT,
    )
    PurchaseOrderItem.objects.create(
        order=order,
        product=product,
        quantity_ordered=10,
        unit_cost=Decimal("60.00"),
    )
    return order


@pytest.fixture
def received_order(supplier, product):
    order = PurchaseOrder.objects.create(
        order_number="PO-TEST-0003",
        supplier=supplier,
        status=PurchaseOrderStatus.RECEIVED,
    )
    PurchaseOrderItem.objects.create(
        order=order,
        product=product,
        quantity_ordered=5,
        quantity_received=5,
        unit_cost=Decimal("60.00"),
    )
    return order
