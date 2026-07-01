"""
Shared pytest fixtures for all products tests.

Fixtures are automatically discovered by pytest for every test file
under products/tests/ (including subdirectories).
"""

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models.role import Role
from accounts.models.user import User
from products.models.category import Category
from products.models.product import Product
from products.models.inventory import InventoryRecord


# ---------------------------------------------------------------------------
# Role fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_role():
    return Role.objects.create(name="Admin", description="Full system access.")


@pytest.fixture
def manager_role():
    return Role.objects.create(name="Manager", description="Product and inventory management.")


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
# Category fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def category():
    return Category.objects.create(
        name="Electronics",
        slug="electronics",
        description="Electronic products.",
        is_active=True,
    )


@pytest.fixture
def child_category(category):
    return Category.objects.create(
        name="Smartphones",
        slug="smartphones",
        parent=category,
        is_active=True,
    )


@pytest.fixture
def inactive_category():
    return Category.objects.create(
        name="Archived Category",
        slug="archived-category",
        is_active=False,
    )


# ---------------------------------------------------------------------------
# Product fixtures
#
# Products are created directly via ORM (not the service) so fixtures
# stay fast and decoupled from service-layer logic under test.
# The post_save signal still fires, so InventoryRecord is created.
# ---------------------------------------------------------------------------

@pytest.fixture
def product(category):
    return Product.objects.create(
        name="Test Phone",
        sku="PHONE-001",
        description="A test product.",
        category=category,
        unit_price="599.99",
        cost_price="400.00",
        unit_of_measure=Product.UnitOfMeasure.PIECE,
        is_active=True,
    )


@pytest.fixture
def second_product(category):
    return Product.objects.create(
        name="Test Tablet",
        sku="TABLET-001",
        description="Another test product.",
        category=category,
        unit_price="399.99",
        cost_price="250.00",
        unit_of_measure=Product.UnitOfMeasure.PIECE,
        is_active=True,
    )


@pytest.fixture
def archived_product(category):
    return Product.objects.create(
        name="Old Model",
        sku="OLD-001",
        category=category,
        unit_price="99.99",
        cost_price="60.00",
        unit_of_measure=Product.UnitOfMeasure.PIECE,
        is_active=False,
    )


@pytest.fixture
def low_stock_product(category):
    """Product whose inventory is at or below the reorder threshold."""
    p = Product.objects.create(
        name="Low Stock Item",
        sku="LOW-001",
        category=category,
        unit_price="10.00",
        cost_price="5.00",
        unit_of_measure=Product.UnitOfMeasure.PIECE,
        is_active=True,
    )
    # The signal creates the record with defaults. Adjust to be low stock.
    InventoryRecord.objects.filter(product=p).update(
        quantity_on_hand=5,
        reorder_threshold=10,
    )
    return p
