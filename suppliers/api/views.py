"""
Suppliers API views.

Two ViewSets cover the full supplier domain:

  SupplierViewSet       — CRUD for suppliers and their contacts
  PurchaseOrderViewSet  — CRUD + lifecycle actions for purchase orders

Each ViewSet is a thin orchestrator:
  validate → delegate to service/selector → return standardised response

No business logic lives here.
"""

from rest_framework import filters, status
from rest_framework.decorators import action
from rest_framework.exceptions import MethodNotAllowed
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, extend_schema_view

from suppliers.selectors.supplier_selector import SupplierSelector
from suppliers.selectors.purchase_order_selector import PurchaseOrderSelector
from suppliers.services.supplier_service import SupplierService
from suppliers.services.purchase_order_service import PurchaseOrderService
from suppliers.serializers.contact_serializer import (
    SupplierContactSerializer,
    SupplierContactWriteSerializer,
)
from suppliers.serializers.supplier_serializer import (
    SupplierListSerializer,
    SupplierDetailSerializer,
    SupplierCreateSerializer,
    SupplierUpdateSerializer,
)
from suppliers.serializers.purchase_order_serializer import (
    PurchaseOrderListSerializer,
    PurchaseOrderDetailSerializer,
    PurchaseOrderCreateSerializer,
    PurchaseOrderUpdateSerializer,
)
from suppliers.permissions.supplier_permissions import CanManageSuppliers
from accounts.permissions.is_admin import IsAdminUser
from common.responses.api_response import success_response, created_response
from common.pagination.standard_pagination import StandardResultsSetPagination
from common.schema.openapi_helpers import paginated_results, success_envelope


# ---------------------------------------------------------------------------
# Supplier ViewSet
# ---------------------------------------------------------------------------

@extend_schema_view(
    list=extend_schema(
        tags=["Suppliers"],
        responses={200: success_envelope(
            paginated_results(SupplierListSerializer, name="SupplierListPaginated"),
            name="SupplierListResponse",
        )},
    ),
    create=extend_schema(
        tags=["Suppliers"],
        request=SupplierCreateSerializer,
        responses={201: success_envelope(SupplierDetailSerializer, name="SupplierCreateResponse")},
    ),
    retrieve=extend_schema(
        tags=["Suppliers"],
        responses={200: success_envelope(SupplierDetailSerializer, name="SupplierDetailResponse")},
    ),
    partial_update=extend_schema(
        tags=["Suppliers"],
        request=SupplierUpdateSerializer,
        responses={200: success_envelope(SupplierDetailSerializer, name="SupplierUpdateResponse")},
    ),
)
class SupplierViewSet(ModelViewSet):
    """
    CRUD operations for suppliers and their contacts.

    PUT and DELETE at the top level are disabled — use PATCH for updates
    and POST /deactivate/ for soft-deletion.
    """

    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["is_active"]
    search_fields = ["name", "email", "phone"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]

    def get_queryset(self):
        return SupplierSelector.get_all_suppliers()

    def get_serializer_class(self):
        if self.action == "list":
            return SupplierListSerializer
        if self.action == "create":
            return SupplierCreateSerializer
        if self.action == "partial_update":
            return SupplierUpdateSerializer
        return SupplierDetailSerializer

    def get_permissions(self):
        write_actions = (
            "create", "partial_update", "deactivate",
            "remove_contact", "set_primary_contact",
        )
        if self.action in write_actions:
            return [CanManageSuppliers()]
        # contacts action handles GET (IsAuthenticated) and POST (CanManageSuppliers)
        # — the POST handler performs its own permission check.
        return [IsAuthenticated()]

    # ------------------------------------------------------------------
    # Standard CRUD overrides — use service/selector + standard envelope
    # ------------------------------------------------------------------

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        data = self.get_paginated_response(
            SupplierListSerializer(page, many=True).data
        ).data
        return success_response(data=data, message="Suppliers retrieved successfully.")

    def create(self, request, *args, **kwargs):
        serializer = SupplierCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        supplier = SupplierService.create_supplier(serializer.validated_data)
        supplier = SupplierSelector.get_supplier_by_id(supplier.pk)
        return created_response(
            data=SupplierDetailSerializer(supplier).data,
            message="Supplier created successfully.",
        )

    def retrieve(self, request, *args, **kwargs):
        supplier = SupplierSelector.get_supplier_by_id(kwargs["pk"])
        return success_response(
            data=SupplierDetailSerializer(supplier).data,
            message="Supplier retrieved successfully.",
        )

    def partial_update(self, request, *args, **kwargs):
        serializer = SupplierUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        supplier = SupplierService.update_supplier(kwargs["pk"], serializer.validated_data)
        return success_response(
            data=SupplierDetailSerializer(supplier).data,
            message="Supplier updated successfully.",
        )

    def update(self, request, *args, **kwargs):
        raise MethodNotAllowed("PUT")

    def destroy(self, request, *args, **kwargs):
        raise MethodNotAllowed("DELETE")

    # ------------------------------------------------------------------
    # Supplier lifecycle action
    # ------------------------------------------------------------------

    @extend_schema(
        tags=["Suppliers"],
        request=None,
        responses={200: success_envelope(SupplierDetailSerializer, name="SupplierDeactivateResponse")},
    )
    @action(detail=True, methods=["post"], url_path="deactivate")
    def deactivate(self, request, pk=None):
        """POST /suppliers/<pk>/deactivate/ — Soft-deactivate a supplier."""
        supplier = SupplierService.deactivate_supplier(pk)
        return success_response(
            data=SupplierDetailSerializer(supplier).data,
            message="Supplier deactivated successfully.",
        )

    # ------------------------------------------------------------------
    # Contact actions
    # ------------------------------------------------------------------

    @extend_schema(
        tags=["Supplier Contacts"],
        responses={200: success_envelope(
            SupplierContactSerializer(many=True),
            name="ContactListResponse",
        )},
    )
    @action(detail=True, methods=["get", "post"], url_path="contacts")
    def contacts(self, request, pk=None):
        """
        GET  /suppliers/<pk>/contacts/ — List contacts for a supplier.
        POST /suppliers/<pk>/contacts/ — Add a contact to a supplier.
        """
        if request.method == "POST":
            permission = CanManageSuppliers()
            if not permission.has_permission(request, self):
                self.permission_denied(request, message=permission.message)

            serializer = SupplierContactWriteSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            contact = SupplierService.add_contact(pk, serializer.validated_data)
            return created_response(
                data=SupplierContactSerializer(contact).data,
                message="Contact added successfully.",
            )

        contacts_qs = SupplierSelector.get_contacts_for_supplier(pk)
        return success_response(
            data=SupplierContactSerializer(contacts_qs, many=True).data,
            message="Contacts retrieved successfully.",
        )

    @extend_schema(
        tags=["Supplier Contacts"],
        responses={204: None},
    )
    @action(
        detail=True,
        methods=["delete"],
        url_path=r"contacts/(?P<contact_pk>[^/.]+)",
    )
    def remove_contact(self, request, pk=None, contact_pk=None):
        """DELETE /suppliers/<pk>/contacts/<contact_pk>/ — Remove a contact."""
        SupplierService.remove_contact(contact_pk)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        tags=["Supplier Contacts"],
        request=None,
        responses={200: success_envelope(
            SupplierContactSerializer,
            name="SetPrimaryContactResponse",
        )},
    )
    @action(
        detail=True,
        methods=["post"],
        url_path=r"contacts/(?P<contact_pk>[^/.]+)/set-primary",
    )
    def set_primary_contact(self, request, pk=None, contact_pk=None):
        """POST /suppliers/<pk>/contacts/<contact_pk>/set-primary/ — Promote a contact."""
        contact = SupplierService.set_primary_contact(contact_pk)
        return success_response(
            data=SupplierContactSerializer(contact).data,
            message="Primary contact updated successfully.",
        )


# ---------------------------------------------------------------------------
# Purchase Order ViewSet
# ---------------------------------------------------------------------------

@extend_schema_view(
    list=extend_schema(
        tags=["Purchase Orders"],
        responses={200: success_envelope(
            paginated_results(PurchaseOrderListSerializer, name="PurchaseOrderListPaginated"),
            name="PurchaseOrderListResponse",
        )},
    ),
    create=extend_schema(
        tags=["Purchase Orders"],
        request=PurchaseOrderCreateSerializer,
        responses={201: success_envelope(PurchaseOrderDetailSerializer, name="PurchaseOrderCreateResponse")},
    ),
    retrieve=extend_schema(
        tags=["Purchase Orders"],
        responses={200: success_envelope(PurchaseOrderDetailSerializer, name="PurchaseOrderDetailResponse")},
    ),
    partial_update=extend_schema(
        tags=["Purchase Orders"],
        request=PurchaseOrderUpdateSerializer,
        responses={200: success_envelope(PurchaseOrderDetailSerializer, name="PurchaseOrderUpdateResponse")},
    ),
)
class PurchaseOrderViewSet(ModelViewSet):
    """
    CRUD + lifecycle operations for purchase orders.

    Status transitions (send → receive → cancel) are exposed as dedicated
    POST actions to make the intent explicit and prevent ambiguous PATCH calls.
    PUT and DELETE are disabled.
    """

    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status", "supplier"]
    search_fields = ["order_number"]
    ordering_fields = ["created_at", "expected_delivery_date"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return PurchaseOrderSelector.get_all_orders()

    def get_serializer_class(self):
        if self.action == "list":
            return PurchaseOrderListSerializer
        if self.action == "create":
            return PurchaseOrderCreateSerializer
        if self.action == "partial_update":
            return PurchaseOrderUpdateSerializer
        return PurchaseOrderDetailSerializer

    def get_permissions(self):
        write_actions = ("create", "partial_update", "send", "receive", "cancel")
        if self.action in write_actions:
            return [CanManageSuppliers()]
        return [IsAuthenticated()]

    # ------------------------------------------------------------------
    # Standard CRUD overrides
    # ------------------------------------------------------------------

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        data = self.get_paginated_response(
            PurchaseOrderListSerializer(page, many=True).data
        ).data
        return success_response(data=data, message="Purchase orders retrieved successfully.")

    def create(self, request, *args, **kwargs):
        serializer = PurchaseOrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = PurchaseOrderService.create_order(serializer.validated_data)
        return created_response(
            data=PurchaseOrderDetailSerializer(order).data,
            message="Purchase order created successfully.",
        )

    def retrieve(self, request, *args, **kwargs):
        order = PurchaseOrderSelector.get_order_by_id(kwargs["pk"])
        return success_response(
            data=PurchaseOrderDetailSerializer(order).data,
            message="Purchase order retrieved successfully.",
        )

    def partial_update(self, request, *args, **kwargs):
        serializer = PurchaseOrderUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        order = PurchaseOrderService.update_order(kwargs["pk"], serializer.validated_data)
        return success_response(
            data=PurchaseOrderDetailSerializer(order).data,
            message="Purchase order updated successfully.",
        )

    def update(self, request, *args, **kwargs):
        raise MethodNotAllowed("PUT")

    def destroy(self, request, *args, **kwargs):
        raise MethodNotAllowed("DELETE")

    # ------------------------------------------------------------------
    # Lifecycle transition actions
    # ------------------------------------------------------------------

    @extend_schema(
        tags=["Purchase Orders"],
        request=None,
        responses={200: success_envelope(PurchaseOrderDetailSerializer, name="PurchaseOrderSendResponse")},
    )
    @action(detail=True, methods=["post"])
    def send(self, request, pk=None):
        """POST /orders/<pk>/send/ — Transition DRAFT → SENT."""
        order = PurchaseOrderService.send_order(pk)
        return success_response(
            data=PurchaseOrderDetailSerializer(order).data,
            message="Purchase order sent successfully.",
        )

    @extend_schema(
        tags=["Purchase Orders"],
        request=None,
        responses={200: success_envelope(PurchaseOrderDetailSerializer, name="PurchaseOrderReceiveResponse")},
    )
    @action(detail=True, methods=["post"])
    def receive(self, request, pk=None):
        """POST /orders/<pk>/receive/ — Transition SENT → RECEIVED and credit inventory."""
        order = PurchaseOrderService.receive_order(pk)
        return success_response(
            data=PurchaseOrderDetailSerializer(order).data,
            message="Purchase order received. Inventory has been updated.",
        )

    @extend_schema(
        tags=["Purchase Orders"],
        request=None,
        responses={200: success_envelope(PurchaseOrderDetailSerializer, name="PurchaseOrderCancelResponse")},
    )
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """POST /orders/<pk>/cancel/ — Cancel a DRAFT or SENT order."""
        order = PurchaseOrderService.cancel_order(pk)
        return success_response(
            data=PurchaseOrderDetailSerializer(order).data,
            message="Purchase order cancelled successfully.",
        )
