"""
Project-level URL configuration for Inventory Management System.

API versioning: /api/v1/
Swagger docs:   /api/schema/swagger-ui/
Admin panel:    /admin/
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

# ---------------------------------------------------------------------------
# API v1 URL patterns
# ---------------------------------------------------------------------------

api_v1_urlpatterns = [
    path("accounts/", include("accounts.api.urls", namespace="accounts-api")),
    path("products/", include("products.api.urls", namespace="products-api")),
    path("suppliers/", include("suppliers.api.urls", namespace="suppliers-api")),
    path("sales/", include("sales.api.urls", namespace="sales-api")),
    path("reports/", include("reports.api.urls", namespace="reports-api")),
]

# ---------------------------------------------------------------------------
# Root URL patterns
# ---------------------------------------------------------------------------

urlpatterns = [
    # Admin
    path("admin/", admin.site.urls),

    # API v1
    path("api/v1/", include((api_v1_urlpatterns, "api-v1"))),

    # OpenAPI schema
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/schema/swagger-ui/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/schema/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]

# ---------------------------------------------------------------------------
# Serve media files in development
# ---------------------------------------------------------------------------

if settings.DEBUG:
    import debug_toolbar
    urlpatterns += [path("__debug__/", include(debug_toolbar.urls))]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
