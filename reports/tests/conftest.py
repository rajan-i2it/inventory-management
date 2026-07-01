"""
Shared pytest fixtures for all reports tests.

Conventions followed (same as accounts/tests/conftest.py):
  - Fixtures do NOT mark themselves with @pytest.mark.django_db.
    DB access is granted automatically when a test is marked with it.
  - Clients use force_authenticate() so JWT token generation is skipped.
  - All monetary values use Decimal to match the ORM field types.
"""

from __future__ import annotations

import datetime
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from accounts.models.role import Role
from accounts.models.user import User
from common.constants.order_constants import OrderStatus


# ---------------------------------------------------------------------------
# Roles & users
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_role():
    return Role.objects.create(name="Admin", description="Full system access.")


@pytest.fixture
def report_user(admin_role):
    """Active user with the Admin role — passes IsReportViewer."""
    return User.objects.create_user(
        email="reporter@example.com",
        password="ReportPass1!",
        first_name="Report",
        last_name="Viewer",
        role=admin_role,
    )


@pytest.fixture
def no_role_user():
    """Active user with no role — blocked by IsReportViewer."""
    return User.objects.create_user(
        email="norole@example.com",
        password="NoRolePass1!",
        first_name="No",
        last_name="Role",
    )


# ---------------------------------------------------------------------------
# API clients
# ---------------------------------------------------------------------------

@pytest.fixture
def api_client():
    """Unauthenticated DRF test client."""
    return APIClient()


@pytest.fixture
def viewer_client(report_user):
    """Client authenticated as a report viewer (Admin role)."""
    client = APIClient()
    client.force_authenticate(user=report_user)
    return client


@pytest.fixture
def denied_client(no_role_user):
    """Client authenticated as a user without a reporting role."""
    client = APIClient()
    client.force_authenticate(user=no_role_user)
    return client


# ---------------------------------------------------------------------------
# Product catalogue
# ---------------------------------------------------------------------------

@pytest.fixture
def category():
    from products.models.category import Category
    return Category.objects.create(name="Electronics", slug="electronics")


@pytest.fixture
def product(category):
    """Active product with default inventory (quantity_on_hand=0, threshold=10)."""
    from products.models.product import Product
    return Product.objects.create(
        name="Laptop",
        sku="LAP-001",
        category=category,
        unit_price=Decimal("999.99"),
        cost_price=Decimal("700.00"),
    )


@pytest.fixture
def product_low_stock(category):
    """Product with stock (3) below reorder threshold (10)."""
    from products.models.inventory import InventoryRecord
    from products.models.product import Product

    prod = Product.objects.create(
        name="USB Cable",
        sku="USB-001",
        category=category,
        unit_price=Decimal("9.99"),
        cost_price=Decimal("4.00"),
    )
    InventoryRecord.objects.update_or_create(
        product=prod,
        defaults={"quantity_on_hand": 3, "reorder_threshold": 10},
    )
    return prod


@pytest.fixture
def product_ok_stock(category):
    """Product with stock (50) well above reorder threshold (10)."""
    from products.models.inventory import InventoryRecord
    from products.models.product import Product

    prod = Product.objects.create(
        name="Monitor",
        sku="MON-001",
        category=category,
        unit_price=Decimal("299.99"),
        cost_price=Decimal("200.00"),
    )
    InventoryRecord.objects.update_or_create(
        product=prod,
        defaults={"quantity_on_hand": 50, "reorder_threshold": 10},
    )
    return prod


# ---------------------------------------------------------------------------
# Sales data
# ---------------------------------------------------------------------------

@pytest.fixture
def confirmed_order(product, report_user):
    """One CONFIRMED SalesOrder with a single OrderItem (1 × £999.99)."""
    from sales.models.order import SalesOrder
    from sales.models.order_item import OrderItem

    order = SalesOrder.objects.create(
        order_number="ORD-TEST-001",
        created_by=report_user,
        status=OrderStatus.CONFIRMED,
        total_amount=Decimal("999.99"),
    )
    OrderItem.objects.create(
        order=order,
        product=product,
        quantity=1,
        unit_price=Decimal("999.99"),
    )
    return order


@pytest.fixture
def multi_day_orders(product, report_user):
    """
    Three CONFIRMED orders on different calendar dates spanning today – 2 days.

    Day 0 (today)       : 1 order, 2 items, revenue = 2 × 999.99
    Day 1 (yesterday)   : 1 order, 1 item,  revenue = 1 × 999.99
    Day 2 (2 days ago)  : 1 order, 1 item,  revenue = 1 × 999.99

    Created with explicit created_at so the date-grouping queries work.
    """
    from django.utils import timezone

    from sales.models.order import SalesOrder
    from sales.models.order_item import OrderItem

    today = timezone.now()
    orders = []

    for days_ago, qty, num in [(0, 2, "002"), (1, 1, "003"), (2, 1, "004")]:
        order_date = today - datetime.timedelta(days=days_ago)
        order = SalesOrder.objects.create(
            order_number=f"ORD-TEST-{num}",
            created_by=report_user,
            status=OrderStatus.CONFIRMED,
            total_amount=Decimal("999.99") * qty,
        )
        # Override created_at after creation (auto_now_add bypassed via update)
        SalesOrder.objects.filter(pk=order.pk).update(created_at=order_date)
        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=qty,
            unit_price=Decimal("999.99"),
        )
        orders.append(order)

    return orders


@pytest.fixture
def today():
    from django.utils import timezone
    return timezone.localdate()
