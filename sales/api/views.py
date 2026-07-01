"""
Sales API views.

A single SalesOrderViewSet covers the full sales order domain:
  - Standard read/write operations (list, create, retrieve)
  - Status lifecycle actions (confirm, fulfil, cancel)
  - Nested items read action

Views are thin orchestrators:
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

from sales.selectors.order_selector import SalesOrderSelector
from sales.services.order_service import SalesOrderService
from sales.serializers.order_serializer import (
    SalesOrderListSerializer,
    SalesOrderDetailSerializer,
    SalesOrderCreateSerializer,
)
from sales.serializers.order_item_serializer import OrderItemSerializer
from sales.permissions.order_permissions import CanManageSalesOrders, CanFulfilOrders
from common.responses.api_response import success_response, created_response
from common.pagination.standard_pagination import StandardResultsSetPagination
from common.schema.openapi_helpers import paginated_results, success_envelope


@extend_schema_view(
    list=extend_schema(
        tags=["Sales Orders"],
        responses={200: success_envelope(
            paginated_results(SalesOrderListSerializer, name="SalesOrderListPaginated"),
            name="SalesOrderListResponse",
        )},
    ),
    create=extend_schema(
        tags=["Sales Orders"],
        request=SalesOrderCreateSerializer,
        responses={201: success_envelope(SalesOrderDetailSerializer, name="SalesOrderCreateResponse")},
    ),
    retrieve=extend_schema(
        tags=["Sales Orders"],
        responses={200: success_envelope(SalesOrderDetailSerializer, name="SalesOrderDetailResponse")},
    ),
)
class SalesOrderViewSet(ModelViewSet):
    """
    CRUD + lifecycle operations for sales orders.

    Orders are immutable after creation — PATCH and DELETE are disabled.
    Status transitions are exposed as dedicated POST actions to make
    intent explicit and prevent ambiguous PATCH calls.
    """

    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status"]
    search_fields = ["order_number", "created_by__email"]
    ordering_fields = ["created_at", "total_amount"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return SalesOrderSelector.get_all_orders()

    def get_serializer_class(self):
        if self.action == "list":
            return SalesOrderListSerializer
        if self.action == "create":
            return SalesOrderCreateSerializer
        return SalesOrderDetailSerializer

    def get_permissions(self):
        if self.action in ("create", "confirm", "cancel"):
            return [CanManageSalesOrders()]
        if self.action == "fulfil":
            return [CanFulfilOrders()]
        # list, retrieve, items → any authenticated user
        return [IsAuthenticated()]

    # ------------------------------------------------------------------
    # Standard CRUD overrides
    # ------------------------------------------------------------------

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        data = self.get_paginated_response(
            SalesOrderListSerializer(page, many=True).data
        ).data
        return success_response(data=data, message="Sales orders retrieved successfully.")

    def create(self, request, *args, **kwargs):
        serializer = SalesOrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = SalesOrderService.create_order(
            data=serializer.validated_data,
            created_by=request.user,
        )
        return created_response(
            data=SalesOrderDetailSerializer(order).data,
            message="Sales order created successfully.",
        )

    def retrieve(self, request, *args, **kwargs):
        order = SalesOrderSelector.get_order_by_id(kwargs["pk"])
        return success_response(
            data=SalesOrderDetailSerializer(order).data,
            message="Sales order retrieved successfully.",
        )

    def update(self, request, *args, **kwargs):
        raise MethodNotAllowed("PUT")

    def partial_update(self, request, *args, **kwargs):
        raise MethodNotAllowed("PATCH")

    def destroy(self, request, *args, **kwargs):
        raise MethodNotAllowed("DELETE")

    # ------------------------------------------------------------------
    # Lifecycle transition actions
    # ------------------------------------------------------------------

    @extend_schema(
        tags=["Sales Orders"],
        request=None,
        responses={200: success_envelope(SalesOrderDetailSerializer, name="SalesOrderConfirmResponse")},
    )
    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        """POST /sales/orders/<pk>/confirm/ — Transition DRAFT → CONFIRMED."""
        order = SalesOrderService.confirm_order(pk)
        return success_response(
            data=SalesOrderDetailSerializer(order).data,
            message="Sales order confirmed successfully.",
        )

    @extend_schema(
        tags=["Sales Orders"],
        request=None,
        responses={200: success_envelope(SalesOrderDetailSerializer, name="SalesOrderFulfilResponse")},
    )
    @action(detail=True, methods=["post"])
    def fulfil(self, request, pk=None):
        """POST /sales/orders/<pk>/fulfil/ — Transition CONFIRMED → FULFILLED and decrement inventory."""
        order = SalesOrderService.fulfil_order(pk)
        return success_response(
            data=SalesOrderDetailSerializer(order).data,
            message="Sales order fulfilled. Inventory has been updated.",
        )

    @extend_schema(
        tags=["Sales Orders"],
        request=None,
        responses={200: success_envelope(SalesOrderDetailSerializer, name="SalesOrderCancelResponse")},
    )
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """POST /sales/orders/<pk>/cancel/ — Cancel a DRAFT or CONFIRMED order."""
        order = SalesOrderService.cancel_order(pk)
        return success_response(
            data=SalesOrderDetailSerializer(order).data,
            message="Sales order cancelled successfully.",
        )

    # ------------------------------------------------------------------
    # Order items action
    # ------------------------------------------------------------------

    @extend_schema(
        tags=["Sales Orders"],
        responses={200: success_envelope(
            OrderItemSerializer(many=True),
            name="OrderItemListResponse",
        )},
    )
    @action(detail=True, methods=["get"], url_path="items")
    def items(self, request, pk=None):
        """GET /sales/orders/<pk>/items/ — List all line items for an order."""
        order = SalesOrderSelector.get_order_by_id(pk)
        return success_response(
            data=OrderItemSerializer(order.items.all(), many=True).data,
            message="Order items retrieved successfully.",
        )
