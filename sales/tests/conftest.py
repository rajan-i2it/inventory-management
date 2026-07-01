"""
Shared pytest fixtures for all sales tests.

Fixtures are automatically discovered by pytest for every test file
under sales/tests/ (including subdirectories).

Prerequisites:
  - "sales" must be in INSTALLED_APPS (config/settings/base.py)
  - /api/v1/sales/ must be mounted in config/urls.py
  - sales migrations must be applied
"""

import pytest
from decimal import Decimal
from django.utils.timezone import now
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models.role import Role
from accounts.models.user import User
from products.models.category import Category
from products.models.product import Product
from products.models.inventory import InventoryRecord
from sales.models.order import SalesOrder
from sales.models.order_item import OrderItem
from common.constants.order_constants import OrderStatus


# ---------------------------------------------------------------------------
# Role fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_role():
    return Role.objects.create(name="Admin", description="Full system access.")


@pytest.fixture
def manager_role():
    return Role.objects.create(name="Manager", description="Sales and inventory management.")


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
# Product / category fixtures
#
# Each fixture creates an independent product so tests that use more than
# one product fixture never share the same DB row.
# The post_save signal auto-creates InventoryRecord with quantity_on_hand=0.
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
    """Active product with 0 stock. Price: $100.00."""
    return Product.objects.create(
        name="Test Widget",
        sku="WGT-001",
        category=category,
        unit_price=Decimal("100.00"),
        cost_price=Decimal("60.00"),
        is_active=True,
    )


@pytest.fixture
def product_with_stock(category):
    """Active product with 100 units pre-loaded. Price: $100.00."""
    p = Product.objects.create(
        name="Stocked Widget",
        sku="WGT-STOCK-001",
        category=category,
        unit_price=Decimal("100.00"),
        cost_price=Decimal("60.00"),
        is_active=True,
    )
    InventoryRecord.objects.filter(product=p).update(quantity_on_hand=100)
    return p


@pytest.fixture
def second_product(category):
    """Second active product with 50 units. Price: $50.00."""
    p = Product.objects.create(
        name="Test Gadget",
        sku="GDG-001",
        category=category,
        unit_price=Decimal("50.00"),
        cost_price=Decimal("30.00"),
        is_active=True,
    )
    InventoryRecord.objects.filter(product=p).update(quantity_on_hand=50)
    return p


@pytest.fixture
def product_no_stock(category):
    """Active product with explicitly zero stock. Price: $25.00."""
    return Product.objects.create(
        name="Zero Stock Item",
        sku="ZST-001",
        category=category,
        unit_price=Decimal("25.00"),
        cost_price=Decimal("15.00"),
        is_active=True,
    )


@pytest.fixture
def archived_product(category):
    """Inactive (archived) product — cannot be added to orders."""
    return Product.objects.create(
        name="Old Model",
        sku="OLD-001",
        category=category,
        unit_price=Decimal("10.00"),
        cost_price=Decimal("5.00"),
        is_active=False,
    )


# ---------------------------------------------------------------------------
# SalesOrder fixtures
#
# Orders and items are created directly via ORM so fixtures stay decoupled
# from the service layer under test.
#
# NOTE: fulfilled_order is created via ORM only — inventory is NOT actually
# decremented. This is intentional: the fixture is used by tests that only
# need an order in FULFILLED status, not tests that verify inventory state.
# ---------------------------------------------------------------------------

@pytest.fixture
def draft_order(admin_user, product):
    """DRAFT order — 1 item (qty=2, $100 each), total=$200.00."""
    order = SalesOrder.objects.create(
        order_number="ORD-TEST-0001",
        created_by=admin_user,
        status=OrderStatus.DRAFT,
        notes="Test draft order.",
        total_amount=Decimal("200.00"),
    )
    OrderItem.objects.create(
        order=order,
        product=product,
        quantity=2,
        unit_price=product.unit_price,
    )
    return order


@pytest.fixture
def confirmed_order(admin_user, product_with_stock):
    """CONFIRMED order — 1 item (qty=5, $100 each), total=$500.00.
    product_with_stock has 100 units — ready for fulfil tests."""
    order = SalesOrder.objects.create(
        order_number="ORD-TEST-0002",
        created_by=admin_user,
        status=OrderStatus.CONFIRMED,
        total_amount=Decimal("500.00"),
        confirmed_at=now(),
    )
    OrderItem.objects.create(
        order=order,
        product=product_with_stock,
        quantity=5,
        unit_price=product_with_stock.unit_price,
    )
    return order


@pytest.fixture
def fulfilled_order(admin_user, product):
    """FULFILLED order (ORM only — inventory NOT decremented)."""
    order = SalesOrder.objects.create(
        order_number="ORD-TEST-0003",
        created_by=admin_user,
        status=OrderStatus.FULFILLED,
        total_amount=Decimal("200.00"),
        confirmed_at=now(),
        fulfilled_at=now(),
    )
    OrderItem.objects.create(
        order=order,
        product=product,
        quantity=2,
        unit_price=product.unit_price,
    )
    return order


@pytest.fixture
def cancelled_order(admin_user, product):
    """CANCELLED order."""
    order = SalesOrder.objects.create(
        order_number="ORD-TEST-0004",
        created_by=admin_user,
        status=OrderStatus.CANCELLED,
        total_amount=Decimal("0.00"),
        cancelled_at=now(),
    )
    OrderItem.objects.create(
        order=order,
        product=product,
        quantity=1,
        unit_price=product.unit_price,
    )
    return order
