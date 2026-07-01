"""
Sales API URL routing.

Uses DRF SimpleRouter to generate standard CRUD routes for SalesOrderViewSet.
Custom actions (@action decorators) are added automatically by the router.

Routes generated:
  GET    /api/v1/sales/orders/                   list
  POST   /api/v1/sales/orders/                   create
  GET    /api/v1/sales/orders/<pk>/              retrieve
  POST   /api/v1/sales/orders/<pk>/confirm/      confirm
  POST   /api/v1/sales/orders/<pk>/fulfil/       fulfil
  POST   /api/v1/sales/orders/<pk>/cancel/       cancel
  GET    /api/v1/sales/orders/<pk>/items/        items
"""

from rest_framework.routers import SimpleRouter

from sales.api.views import SalesOrderViewSet

app_name = "sales-api"

router = SimpleRouter()
router.register("orders", SalesOrderViewSet, basename="sales-order")

urlpatterns = router.urls
