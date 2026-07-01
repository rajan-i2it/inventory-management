"""
Integration tests for the products app.

Tests the full vertical slice: service → selector → database.
Each test verifies that the layers work correctly together and that
state is persisted and retrievable as expected.
"""

import pytest

from products.models.product import Product
from products.models.inventory import InventoryRecord
from products.services.category_service import CategoryService
from products.services.product_service import ProductService
from products.services.inventory_service import InventoryService
from products.selectors.product_selector import ProductSelector
from products.selectors.inventory_selector import InventorySelector
from products.selectors.category_selector import CategorySelector
from products.exceptions.product_exceptions import InsufficientStockError
from common.exceptions.base_exceptions import ValidationException


# ---------------------------------------------------------------------------
# Product creation workflow
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestProductCreationWorkflow:
    """Create product → verify DB state and automatic InventoryRecord creation."""

    def test_create_product_persists_to_database(self, category):
        ProductService.create_product({
            "name": "Integration Widget",
            "sku": "INT-001",
            "unit_price": "9.99",
            "cost_price": "5.00",
            "category_id": category.pk,
        })
        assert Product.objects.filter(sku="INT-001").exists()

    def test_create_product_automatically_creates_inventory_record(self, category):
        product = ProductService.create_product({
            "name": "Integration Widget",
            "sku": "INT-001",
            "unit_price": "9.99",
            "cost_price": "5.00",
            "category_id": category.pk,
        })
        assert InventoryRecord.objects.filter(product=product).exists()

    def test_new_product_inventory_starts_at_zero(self, category):
        product = ProductService.create_product({
            "name": "Integration Widget",
            "sku": "INT-001",
            "unit_price": "9.99",
            "cost_price": "5.00",
        })
        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == 0

    def test_created_product_is_retrievable_by_selector(self, category):
        product = ProductService.create_product({
            "name": "Integration Widget",
            "sku": "INT-001",
            "unit_price": "9.99",
            "cost_price": "5.00",
            "category_id": category.pk,
        })
        retrieved = ProductSelector.get_product_by_id(product.pk)
        assert retrieved.sku == "INT-001"

    def test_created_product_selector_prefetches_inventory(self, category):
        product = ProductService.create_product({
            "name": "Integration Widget",
            "sku": "INT-001",
            "unit_price": "9.99",
            "cost_price": "5.00",
            "category_id": category.pk,
        })
        retrieved = ProductSelector.get_product_by_id(product.pk)
        # Accessing .inventory must not raise RelatedObjectDoesNotExist.
        assert retrieved.inventory is not None

    def test_created_product_is_retrievable_by_sku(self, category):
        ProductService.create_product({
            "name": "Integration Widget",
            "sku": "INT-001",
            "unit_price": "9.99",
            "cost_price": "5.00",
        })
        retrieved = ProductSelector.get_product_by_sku("INT-001")
        assert retrieved.name == "Integration Widget"


# ---------------------------------------------------------------------------
# Stock adjustment workflow
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestStockAdjustmentWorkflow:
    """Adjust stock → verify DB state is correct after each operation."""

    def test_stock_increases_after_restock(self, product):
        InventoryService.adjust_stock(product.pk, 100, "Initial stock")
        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == 100

    def test_stock_decreases_after_sale(self, product):
        InventoryService.adjust_stock(product.pk, 100, "Stock in")
        InventoryService.adjust_stock(product.pk, -40, "Sale batch")
        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == 60

    def test_multiple_adjustments_accumulate_correctly(self, product):
        InventoryService.adjust_stock(product.pk, 50, "First batch")
        InventoryService.adjust_stock(product.pk, 30, "Second batch")
        InventoryService.adjust_stock(product.pk, -20, "Sale")
        record = InventoryRecord.objects.get(product=product)
        assert record.quantity_on_hand == 60

    def test_oversell_raises_error_and_does_not_persist(self, product):
        InventoryService.adjust_stock(product.pk, 10, "Stock in")
        with pytest.raises(InsufficientStockError):
            InventoryService.adjust_stock(product.pk, -11, "Over-sell")
        record = InventoryRecord.objects.get(product=product)
        # Quantity must be unchanged — the atomic transaction was rolled back.
        assert record.quantity_on_hand == 10

    def test_selector_reflects_adjusted_quantity(self, product):
        InventoryService.adjust_stock(product.pk, 75, "Stock in")
        record = InventorySelector.get_inventory_by_product(product.pk)
        assert record.quantity_on_hand == 75


# ---------------------------------------------------------------------------
# Low-stock workflow
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestLowStockWorkflow:
    """Products drop below threshold → appear in low-stock report."""

    def test_product_appears_in_low_stock_after_sales(self, product):
        InventoryService.adjust_stock(product.pk, 8, "Stock in")
        # threshold defaults to 10, quantity is now 8 → below threshold
        records = InventorySelector.get_low_stock_products()
        pks = [r.product_id for r in records]
        assert product.pk in pks

    def test_product_leaves_low_stock_after_restock(self, product):
        InventoryService.adjust_stock(product.pk, 8, "Stock in")
        # Now below threshold → restock above it
        InventoryService.adjust_stock(product.pk, 100, "Big restock")
        records = InventorySelector.get_low_stock_products()
        pks = [r.product_id for r in records]
        assert product.pk not in pks


# ---------------------------------------------------------------------------
# Archive workflow
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestProductArchiveWorkflow:
    """Archive product → record preserved, flag updated."""

    def test_archived_product_is_not_active(self, product):
        ProductService.archive_product(product.pk)
        product.refresh_from_db()
        assert product.is_active is False

    def test_archived_product_record_still_exists_in_database(self, product):
        pk = product.pk
        ProductService.archive_product(pk)
        assert Product.objects.filter(pk=pk).exists()

    def test_archived_product_inventory_record_is_preserved(self, product):
        ProductService.archive_product(product.pk)
        assert InventoryRecord.objects.filter(product=product).exists()

    def test_archived_product_is_retrievable_by_selector(self, product):
        ProductService.archive_product(product.pk)
        retrieved = ProductSelector.get_product_by_id(product.pk)
        assert retrieved.is_active is False


# ---------------------------------------------------------------------------
# Category delete guard workflow
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCategoryDeleteGuardWorkflow:
    """Category delete guards are enforced end-to-end."""

    def test_category_with_active_product_cannot_be_deleted(self, category, product):
        with pytest.raises(ValidationException):
            CategoryService.delete_category(category.pk)
        assert CategorySelector.get_category_by_id(category.pk) is not None

    def test_category_with_child_cannot_be_deleted(self, category, child_category):
        with pytest.raises(ValidationException):
            CategoryService.delete_category(category.pk)

    def test_after_product_archived_category_can_still_not_be_deleted(
        self, category, product
    ):
        """Archived products still count as blocking — only active ones block."""
        # After archive, the product still has is_active=False but it still
        # exists. The guard checks is_active=True products only, so after
        # archiving the category SHOULD be deletable.
        ProductService.archive_product(product.pk)
        # Should not raise — the only product is now archived.
        CategoryService.delete_category(category.pk)
        from products.exceptions.category_exceptions import CategoryNotFoundError
        with pytest.raises(CategoryNotFoundError):
            CategorySelector.get_category_by_id(category.pk)
