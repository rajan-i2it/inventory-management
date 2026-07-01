"""
Products API URL routing.

All routes mounted under /api/v1/products/ from config/urls.py.
"""

from django.urls import path
from products.api import views

app_name = "products-api"

urlpatterns = [
    # Categories
    path("categories/", views.CategoryListCreateView.as_view(), name="category-list-create"),
    path("categories/<int:pk>/", views.CategoryRetrieveUpdateDestroyView.as_view(), name="category-detail"),

    # Products
    path("", views.ProductListCreateView.as_view(), name="product-list-create"),
    path("<int:pk>/", views.ProductRetrieveUpdateView.as_view(), name="product-detail"),
    path("<int:pk>/archive/", views.ProductArchiveView.as_view(), name="product-archive"),

    # Inventory
    path("<int:pk>/inventory/", views.ProductInventoryView.as_view(), name="product-inventory"),
    path("<int:pk>/inventory/adjust/", views.InventoryAdjustView.as_view(), name="inventory-adjust"),
    path("inventory/low-stock/", views.LowStockListView.as_view(), name="low-stock-list"),
]
