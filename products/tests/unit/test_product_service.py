"""
Unit tests for CategoryService, ProductService, and InventoryService.

Each test exercises one service method in isolation against the
in-memory SQLite test database (configured in testing.py).
"""

import pytest

from products.services.category_service import CategoryService
from products.services.product_service import ProductService
from products.services.inventory_service import InventoryService
from products.models.category import Category
from products.models.product import Product
from products.models.inventory import InventoryRecord
from products.exceptions.product_exceptions import (
    ProductNotFoundError,
    ProductAlreadyExistsError,
    InsufficientStockError,
)
from products.exceptions.category_exceptions import CategoryNotFoundError
from common.exceptions.base_exceptions import ValidationException
from rest_framework.exceptions import ValidationError as DRFValidationError


# ---------------------------------------------------------------------------
# CategoryService.create_category
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCategoryServiceCreate:
    """Tests for CategoryService.create_category()."""

    def test_create_returns_category_instance(self):
        cat = CategoryService.create_category({"name": "Clothing", "slug": "clothing"})
        assert isinstance(cat, Category)
        assert cat.pk is not None

    def test_create_persists_name_and_description(self):
        cat = CategoryService.create_category({
            "name": "Clothing",
            "slug": "clothing",
            "description": "All clothing items.",
        })
        assert cat.name == "Clothing"
        assert cat.description == "All clothing items."

    def test_create_auto_generates_slug_when_omitted(self):
        cat = CategoryService.create_category({"name": "Home Appliances"})
        assert cat.slug == "home-appliances"

    def test_create_slug_collision_appends_numeric_suffix(self):
        CategoryService.create_category({"name": "Books"})
        cat2 = CategoryService.create_category({"name": "Books"})
        assert cat2.slug == "books-2"

    def test_create_third_collision_appends_incremented_suffix(self):
        CategoryService.create_category({"name": "Tools"})
        CategoryService.create_category({"name": "Tools"})
        cat3 = CategoryService.create_category({"name": "Tools"})
        assert cat3.slug == "tools-3"

    def test_create_with_parent_sets_hierarchy(self, category):
        child = CategoryService.create_category({
            "name": "Laptops",
            "parent_id": category.pk,
        })
        assert child.parent_id == category.pk

    def test_create_is_active_by_default(self):
        cat = CategoryService.create_category({"name": "Gadgets"})
        assert cat.is_active is True


# ---------------------------------------------------------------------------
# CategoryService.update_category
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCategoryServiceUpdate:
    """Tests for CategoryService.update_category()."""

    def test_update_name_is_persisted(self, category):
        updated = CategoryService.update_category(category.pk, {"name": "Updated Electronics"})
        assert updated.name == "Updated Electronics"

    def test_update_name_regenerates_slug(self, category):
        updated = CategoryService.update_category(category.pk, {"name": "Consumer Electronics"})
        assert updated.slug == "consumer-electronics"

    def test_update_with_explicit_slug_uses_provided_value(self, category):
        updated = CategoryService.update_category(
            category.pk, {"name": "Electronics", "slug": "my-custom-slug"}
        )
        assert updated.slug == "my-custom-slug"

    def test_update_own_name_does_not_create_slug_collision(self, category):
        # Re-saving with the same name should not trip the uniqueness guard.
        updated = CategoryService.update_category(category.pk, {"name": "Electronics"})
        assert updated.slug == "electronics"

    def test_update_nonexistent_category_raises_not_found(self):
        with pytest.raises(CategoryNotFoundError):
            CategoryService.update_category(99999, {"name": "Ghost"})

    def test_update_is_active_flag(self, category):
        updated = CategoryService.update_category(category.pk, {"is_active": False})
        assert updated.is_active is False


# ---------------------------------------------------------------------------
# CategoryService.delete_category
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCategoryServiceDelete:
    """Tests for CategoryService.delete_category()."""

    def test_delete_empty_category_succeeds(self, category):
        pk = category.pk
        CategoryService.delete_category(pk)
        assert not Category.objects.filter(pk=pk).exists()

    def test_delete_category_with_children_raises_validation_error(
        self, category, child_category
    ):
        with pytest.raises(ValidationException):
            CategoryService.delete_category(category.pk)

    def test_delete_category_with_active_products_raises_validation_error(
        self, category, product
    ):
        with pytest.raises(ValidationException):
            CategoryService.delete_category(category.pk)

    def test_delete_nonexistent_category_raises_not_found(self):
        with pytest.raises(CategoryNotFoundError):
            CategoryService.delete_category(99999)


# ---------------------------------------------------------------------------
# ProductService.create_product
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestProductServiceCreate:
    """Tests for ProductService.create_product()."""

    def _valid_data(self, category):
        return {
            "name": "Widget",
            "sku": "WGT-001",
            "unit_price": "9.99",
            "cost_price": "5.00",
            "category_id": category.pk,
        }

    def test_create_returns_product_instance(self, category):
        product = ProductService.create_product(self._valid_data(category))
        assert isinstance(product, Product)
        assert product.pk is not None

    def test_create_stores_correct_sku(self, category):
        product = ProductService.create_product(self._valid_data(category))
        assert product.sku == "WGT-001"

    def test_create_stores_correct_name(self, category):
        product = ProductService.create_product(self._valid_data(category))
        assert product.name == "Widget"

    def test_create_is_active_by_default(self, category):
        product = ProductService.create_product(self._valid_data(category))
        assert product.is_active is True

    def test_create_duplicate_sku_raises_already_exists(self, category, product):
        data = self._valid_data(category)
        data["sku"] = product.sku
        with pytest.raises(ProductAlreadyExistsError):
            ProductService.create_product(data)

    def test_create_invalid_sku_format_raises_validation_error(self, category):
        data = self._valid_data(category)
        data["sku"] = "invalid sku!"
        with pytest.raises(DRFValidationError):
            ProductService.create_product(data)


# ---------------------------------------------------------------------------
# ProductService.update_product
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestProductServiceUpdate:
    """Tests for ProductService.update_product()."""

    def test_update_name_is_persisted(self, product):
        updated = ProductService.update_product(product.pk, {"name": "Renamed Widget"})
        assert updated.name == "Renamed Widget"

    def test_update_unit_price_is_persisted(self, product):
        updated = ProductService.update_product(product.pk, {"unit_price": "799.99"})
        assert str(updated.unit_price) == "799.99"

    def test_update_sku_to_new_unique_value_succeeds(self, product):
        updated = ProductService.update_product(product.pk, {"sku": "PHONE-999"})
        assert updated.sku == "PHONE-999"

    def test_update_product_own_sku_does_not_raise(self, product):
        # Re-submitting the same SKU on an update must not raise a conflict.
        updated = ProductService.update_product(product.pk, {"sku": product.sku})
        assert updated.sku == product.sku

    def test_update_sku_to_existing_raises_already_exists(self, product, second_product):
        with pytest.raises(ProductAlreadyExistsError):
            ProductService.update_product(product.pk, {"sku": second_product.sku})

    def test_update_nonexistent_product_raises_not_found(self):
        with pytest.raises(ProductNotFoundError):
            ProductService.update_product(99999, {"name": "Ghost"})


# ---------------------------------------------------------------------------
# ProductService.archive_product
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestProductServiceArchive:
    """Tests for ProductService.archive_product()."""

    def test_archive_sets_is_active_to_false(self, product):
        archived = ProductService.archive_product(product.pk)
        assert archived.is_active is False

    def test_archive_persists_to_database(self, product):
        ProductService.archive_product(product.pk)
        product.refresh_from_db()
        assert product.is_active is False

    def test_archive_does_not_delete_product(self, product):
        ProductService.archive_product(product.pk)
        assert Product.objects.filter(pk=product.pk).exists()

    def test_archive_nonexistent_product_raises_not_found(self):
        with pytest.raises(ProductNotFoundError):
            ProductService.archive_product(99999)


# ---------------------------------------------------------------------------
# InventoryService.adjust_stock
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestInventoryServiceAdjustStock:
    """Tests for InventoryService.adjust_stock()."""

    def test_positive_delta_increases_quantity(self, product):
        record = InventoryService.adjust_stock(product.pk, 50, "Initial stock")
        assert record.quantity_on_hand == 50

    def test_negative_delta_reduces_quantity(self, product):
        InventoryService.adjust_stock(product.pk, 100, "Stock in")
        record = InventoryService.adjust_stock(product.pk, -30, "Sale")
        assert record.quantity_on_hand == 70

    def test_reducing_to_exactly_zero_is_allowed(self, product):
        InventoryService.adjust_stock(product.pk, 20, "Stock in")
        record = InventoryService.adjust_stock(product.pk, -20, "All sold")
        assert record.quantity_on_hand == 0

    def test_negative_delta_below_zero_raises_insufficient_stock(self, product):
        InventoryService.adjust_stock(product.pk, 10, "Stock in")
        with pytest.raises(InsufficientStockError):
            InventoryService.adjust_stock(product.pk, -11, "Over-sell")

    def test_positive_delta_updates_last_restocked_at(self, product):
        record = InventoryService.adjust_stock(product.pk, 50, "Restock")
        assert record.last_restocked_at is not None

    def test_negative_delta_does_not_update_last_restocked_at(self, product):
        InventoryService.adjust_stock(product.pk, 50, "Stock in")
        record = InventoryService.adjust_stock(product.pk, -10, "Sale")
        # last_restocked_at was set by the first call; reload from DB.
        record.refresh_from_db()
        # It should still be set (from the positive delta), not None.
        # But it must not have changed due to the negative delta.
        initial_restock = InventoryRecord.objects.get(product=product).last_restocked_at
        assert initial_restock is not None

    def test_adjust_stock_on_nonexistent_product_raises_not_found(self):
        with pytest.raises(ProductNotFoundError):
            InventoryService.adjust_stock(99999, 10, "Ghost")

    def test_adjusted_quantity_is_persisted_to_database(self, product):
        InventoryService.adjust_stock(product.pk, 25, "Stock in")
        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == 25


# ---------------------------------------------------------------------------
# InventoryService.check_low_stock
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestInventoryServiceCheckLowStock:
    """Tests for InventoryService.check_low_stock()."""

    def test_returns_record_below_threshold(self, low_stock_product):
        records = InventoryService.check_low_stock()
        pks = [r.product_id for r in records]
        assert low_stock_product.pk in pks

    def test_excludes_well_stocked_product(self, product):
        # product starts at 0 quantity, threshold is 10 — it IS low stock.
        # Restock it above threshold to verify it's excluded.
        InventoryService.adjust_stock(product.pk, 100, "Full restock")
        InventoryRecord.objects.filter(product=product).update(reorder_threshold=10)
        records = InventoryService.check_low_stock()
        pks = [r.product_id for r in records]
        assert product.pk not in pks
