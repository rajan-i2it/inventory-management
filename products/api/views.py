"""
Products API views.

GenericAPIView is used as the base for every view so we get:
  - filter_queryset()     — applies all DEFAULT_FILTER_BACKENDS automatically
  - paginate_queryset()   — delegates to the configured pagination_class
  - get_serializer_class() — selects the correct serializer per HTTP method
  - get_queryset()        — single override point for the base QuerySet

Views remain thin orchestrators:
  validate → delegate to service/selector → return standardised response
No business logic lives here.
"""

from rest_framework import generics, filters, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema

from products.serializers.category_serializer import CategorySerializer, CategoryWriteSerializer
from products.serializers.product_serializer import (
    ProductListSerializer,
    ProductDetailSerializer,
    ProductCreateSerializer,
    ProductUpdateSerializer,
)
from products.serializers.inventory_serializer import (
    InventoryRecordSerializer,
    LowStockItemSerializer,
    StockAdjustSerializer,
)
from products.services.category_service import CategoryService
from products.services.product_service import ProductService
from products.services.inventory_service import InventoryService
from products.selectors.category_selector import CategorySelector
from products.selectors.product_selector import ProductSelector
from products.selectors.inventory_selector import InventorySelector
from products.permissions.product_permissions import CanManageProducts
from accounts.permissions.is_admin import IsAdminUser
from common.responses.api_response import success_response, created_response
from common.pagination.standard_pagination import StandardResultsSetPagination
from common.schema.openapi_helpers import paginated_results, success_envelope


# ---------------------------------------------------------------------------
# Category views
# ---------------------------------------------------------------------------

class CategoryListCreateView(generics.GenericAPIView):
    """
    GET  /api/v1/products/categories/  — List all active categories
    POST /api/v1/products/categories/  — Create a category (admin/manager)
    """

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]

    def get_permissions(self):
        if self.request.method == "POST":
            return [CanManageProducts()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CategoryWriteSerializer
        return CategorySerializer

    def get_queryset(self):
        return CategorySelector.get_all_categories()

    @extend_schema(
        tags=["Categories"],
        responses={
            200: success_envelope(
                CategorySerializer(many=True),
                name="CategoryListResponse",
            ),
        },
    )
    def get(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = CategorySerializer(queryset, many=True)
        return success_response(
            data=serializer.data,
            message="Categories retrieved successfully.",
        )

    @extend_schema(
        tags=["Categories"],
        request=CategoryWriteSerializer,
        responses={
            201: success_envelope(CategorySerializer, name="CategoryCreateResponse"),
        },
    )
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = CategoryService.create_category(serializer.validated_data)
        return created_response(
            data=CategorySerializer(category).data,
            message="Category created successfully.",
        )


class CategoryRetrieveUpdateDestroyView(generics.GenericAPIView):
    """
    GET    /api/v1/products/categories/<pk>/  — Retrieve category
    PATCH  /api/v1/products/categories/<pk>/  — Update category (admin/manager)
    DELETE /api/v1/products/categories/<pk>/  — Delete category (admin/manager)
    """

    def get_permissions(self):
        if self.request.method in ("PATCH", "DELETE"):
            return [CanManageProducts()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return CategoryWriteSerializer
        return CategorySerializer

    @extend_schema(
        tags=["Categories"],
        responses={
            200: success_envelope(CategorySerializer, name="CategoryDetailResponse"),
        },
    )
    def get(self, request, pk):
        category = CategorySelector.get_category_by_id(pk)
        return success_response(
            data=CategorySerializer(category).data,
            message="Category retrieved successfully.",
        )

    @extend_schema(
        tags=["Categories"],
        request=CategoryWriteSerializer,
        responses={
            200: success_envelope(CategorySerializer, name="CategoryUpdateResponse"),
        },
    )
    def patch(self, request, pk):
        serializer = self.get_serializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        category = CategoryService.update_category(pk, serializer.validated_data)
        return success_response(
            data=CategorySerializer(category).data,
            message="Category updated successfully.",
        )

    @extend_schema(
        tags=["Categories"],
        responses={204: None},
    )
    def delete(self, request, pk):
        CategoryService.delete_category(pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Product views
# ---------------------------------------------------------------------------

class ProductListCreateView(generics.GenericAPIView):
    """
    GET  /api/v1/products/  — Paginated, filterable product list
    POST /api/v1/products/  — Create a product (admin/manager)
    """

    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["category", "is_active"]
    search_fields = ["name", "sku"]
    ordering_fields = ["name", "unit_price", "created_at"]
    ordering = ["name"]

    def get_permissions(self):
        if self.request.method == "POST":
            return [CanManageProducts()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ProductCreateSerializer
        return ProductListSerializer

    def get_queryset(self):
        return ProductSelector.get_all_products()

    @extend_schema(
        tags=["Products"],
        responses={
            200: success_envelope(
                paginated_results(ProductListSerializer, name="ProductListPaginated"),
                name="ProductListResponse",
            ),
        },
    )
    def get(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = ProductListSerializer(page, many=True)
        data = self.get_paginated_response(serializer.data).data
        return success_response(
            data=data,
            message="Products retrieved successfully.",
        )

    @extend_schema(
        tags=["Products"],
        request=ProductCreateSerializer,
        responses={
            201: success_envelope(ProductDetailSerializer, name="ProductCreateResponse"),
        },
    )
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = ProductService.create_product(serializer.validated_data)
        # Re-fetch with all related data for the response.
        product = ProductSelector.get_product_by_id(product.pk)
        return created_response(
            data=ProductDetailSerializer(product).data,
            message="Product created successfully.",
        )


class ProductRetrieveUpdateView(generics.GenericAPIView):
    """
    GET   /api/v1/products/<pk>/  — Retrieve full product details
    PATCH /api/v1/products/<pk>/  — Partial update (admin/manager)
    """

    def get_permissions(self):
        if self.request.method == "PATCH":
            return [CanManageProducts()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return ProductUpdateSerializer
        return ProductDetailSerializer

    @extend_schema(
        tags=["Products"],
        responses={
            200: success_envelope(ProductDetailSerializer, name="ProductDetailResponse"),
        },
    )
    def get(self, request, pk):
        product = ProductSelector.get_product_by_id(pk)
        return success_response(
            data=ProductDetailSerializer(product).data,
            message="Product retrieved successfully.",
        )

    @extend_schema(
        tags=["Products"],
        request=ProductUpdateSerializer,
        responses={
            200: success_envelope(ProductDetailSerializer, name="ProductUpdateResponse"),
        },
    )
    def patch(self, request, pk):
        serializer = self.get_serializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        product = ProductService.update_product(pk, serializer.validated_data)
        return success_response(
            data=ProductDetailSerializer(product).data,
            message="Product updated successfully.",
        )


class ProductArchiveView(generics.GenericAPIView):
    """
    POST /api/v1/products/<pk>/archive/  — Soft-archive a product (admin only)
    """

    permission_classes = [IsAdminUser]
    serializer_class = ProductDetailSerializer

    @extend_schema(
        tags=["Products"],
        responses={
            200: success_envelope(ProductDetailSerializer, name="ProductArchiveResponse"),
        },
    )
    def post(self, request, pk):
        product = ProductService.archive_product(pk)
        return success_response(
            data=ProductDetailSerializer(product).data,
            message="Product archived successfully.",
        )


# ---------------------------------------------------------------------------
# Inventory views
# ---------------------------------------------------------------------------

class ProductInventoryView(generics.GenericAPIView):
    """
    GET /api/v1/products/<pk>/inventory/  — Current stock for a product
    """

    permission_classes = [IsAuthenticated]
    serializer_class = InventoryRecordSerializer

    @extend_schema(
        tags=["Inventory"],
        responses={
            200: success_envelope(InventoryRecordSerializer, name="ProductInventoryResponse"),
        },
    )
    def get(self, request, pk):
        record = InventorySelector.get_inventory_by_product(pk)
        return success_response(
            data=InventoryRecordSerializer(record).data,
            message="Inventory retrieved successfully.",
        )


class InventoryAdjustView(generics.GenericAPIView):
    """
    POST /api/v1/products/<pk>/inventory/adjust/  — Adjust stock level
    """

    permission_classes = [CanManageProducts]
    serializer_class = StockAdjustSerializer

    @extend_schema(
        tags=["Inventory"],
        request=StockAdjustSerializer,
        responses={
            200: success_envelope(InventoryRecordSerializer, name="InventoryAdjustResponse"),
        },
    )
    def post(self, request, pk):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        record = InventoryService.adjust_stock(
            product_id=pk,
            **serializer.validated_data,
        )
        return success_response(
            data=InventoryRecordSerializer(record).data,
            message="Stock adjusted successfully.",
        )


class LowStockListView(generics.GenericAPIView):
    """
    GET /api/v1/products/inventory/low-stock/  — Products below reorder threshold
    """

    permission_classes = [IsAuthenticated]
    serializer_class = LowStockItemSerializer

    @extend_schema(
        tags=["Inventory"],
        responses={
            200: success_envelope(
                LowStockItemSerializer(many=True),
                name="LowStockListResponse",
            ),
        },
    )
    def get(self, request):
        records = InventoryService.check_low_stock()
        serializer = self.get_serializer(records, many=True)
        return success_response(
            data=serializer.data,
            message="Low stock products retrieved successfully.",
        )
