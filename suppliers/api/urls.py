"""
Suppliers API URL routing.

Uses DRF SimpleRouter to generate standard CRUD routes for both ViewSets.
Custom actions (@action decorators) are added automatically by the router.

Routes generated:
  Suppliers
    GET    /api/v1/suppliers/                                         list
    POST   /api/v1/suppliers/                                         create
    GET    /api/v1/suppliers/<pk>/                                    retrieve
    PATCH  /api/v1/suppliers/<pk>/                                    partial_update
    POST   /api/v1/suppliers/<pk>/deactivate/                         deactivate
    GET    /api/v1/suppliers/<pk>/contacts/                           contacts (list)
    POST   /api/v1/suppliers/<pk>/contacts/                           contacts (add)
    DELETE /api/v1/suppliers/<pk>/contacts/<contact_pk>/              remove_contact
    POST   /api/v1/suppliers/<pk>/contacts/<contact_pk>/set-primary/  set_primary_contact

  Purchase Orders
    GET    /api/v1/suppliers/orders/                                  list
    POST   /api/v1/suppliers/orders/                                  create
    GET    /api/v1/suppliers/orders/<pk>/                             retrieve
    PATCH  /api/v1/suppliers/orders/<pk>/                             partial_update
    POST   /api/v1/suppliers/orders/<pk>/send/                        send
    POST   /api/v1/suppliers/orders/<pk>/receive/                     receive
    POST   /api/v1/suppliers/orders/<pk>/cancel/                      cancel
"""

from rest_framework.routers import SimpleRouter

from suppliers.api.views import SupplierViewSet, PurchaseOrderViewSet

app_name = "suppliers-api"

router = SimpleRouter()
router.register("orders", PurchaseOrderViewSet, basename="purchase-order")
router.register("", SupplierViewSet, basename="supplier")

urlpatterns = router.urls
