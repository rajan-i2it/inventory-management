"""
Custom QuerySet classes for the reports application.

Lowest layer of the reporting stack — the only place where aggregation,
annotation, and GROUP BY logic lives.

Model facts (confirmed from source):
  SalesOrder   : created_at, status, total_amount
  OrderItem    : order (FK→SalesOrder), product (FK→Product), quantity, unit_price
  Product      : id, name, sku, category (FK→Category), is_active
  InventoryRecord : product (O2O→Product), quantity_on_hand, reorder_threshold
  Category     : name

Revenue strategy:
  All revenue is computed at the OrderItem level (quantity × unit_price) so that
  it is consistent whether we group by day, month, or product.  Using OrderItem
  also avoids double-counting that would occur if we joined SalesOrder → OrderItem
  and still tried to SUM SalesOrder.total_amount.

MySQL compatibility:
  SUM(DISTINCT …) with a non-trivial expression is not supported by MySQL.
  Instead we always query from the fact table (OrderItem) and use
  COUNT("order_id", distinct=True) for order counts.
"""

from __future__ import annotations

import datetime
from decimal import Decimal

from django.db.models import (
    Count,
    DecimalField,
    ExpressionWrapper,
    F,
    IntegerField,
    QuerySet,
    Sum,
    Value,
)
from django.db.models.functions import Coalesce, ExtractMonth, ExtractYear, TruncDate

from common.constants.order_constants import OrderStatus

# Only count orders that represent committed revenue.
_REVENUE_STATUSES = [OrderStatus.CONFIRMED, OrderStatus.FULFILLED]

# Reusable expression: line-item revenue = quantity × unit_price
_LINE_REVENUE = ExpressionWrapper(
    F("quantity") * F("unit_price"),
    output_field=DecimalField(max_digits=14, decimal_places=2),
)


class SalesReportQuerySet:
    """
    Query builder for sales-related reports.

    All methods query from ``OrderItem`` (the fact table) to avoid
    double-counting when both order-level and item-level metrics are
    needed in the same GROUP BY.
    """

    @staticmethod
    def daily_aggregated(
        date_from: datetime.date | None = None,
        date_to: datetime.date | None = None,
    ) -> QuerySet:
        """
        Return a ValuesQuerySet grouped by calendar date.

        Each row contains:
            date             – datetime.date
            total_orders     – COUNT of distinct SalesOrder PKs
            total_revenue    – SUM(quantity × unit_price)
            total_items_sold – SUM(quantity)

        Result is ordered date descending (most recent first).

        Args:
            date_from: Inclusive lower bound on order creation date (optional).
            date_to:   Inclusive upper bound on order creation date (optional).
        """
        from sales.models.order_item import OrderItem

        qs = OrderItem.objects.filter(
            order__status__in=_REVENUE_STATUSES,
        )
        if date_from:
            qs = qs.filter(order__created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(order__created_at__date__lte=date_to)

        return (
            qs.annotate(date=TruncDate("order__created_at"))
            .values("date")
            .annotate(
                total_orders=Count("order_id", distinct=True),
                total_revenue=Coalesce(
                    Sum(_LINE_REVENUE),
                    Value(Decimal("0.00")),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                ),
                total_items_sold=Coalesce(
                    Sum("quantity"),
                    Value(0),
                    output_field=IntegerField(),
                ),
            )
            .order_by("-date")
        )

    @staticmethod
    def monthly_aggregated(
        year: int | None = None,
        month: int | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
    ) -> QuerySet:
        """
        Return a ValuesQuerySet grouped by (year, month).

        Each row contains:
            year             – int (e.g. 2025)
            month            – int (1–12)
            total_orders     – COUNT of distinct SalesOrder PKs
            total_revenue    – SUM(quantity × unit_price)
            total_items_sold – SUM(quantity)

        Result is ordered year desc, month desc.

        Args:
            year:      Restrict to a single calendar year (optional).
            month:     Restrict to a single month within ``year`` (optional).
            year_from: Inclusive lower year bound for a range (optional).
            year_to:   Inclusive upper year bound for a range (optional).
        """
        from sales.models.order_item import OrderItem

        qs = OrderItem.objects.filter(
            order__status__in=_REVENUE_STATUSES,
        )

        if year:
            qs = qs.filter(order__created_at__year=year)
            if month:
                qs = qs.filter(order__created_at__month=month)
        else:
            if year_from:
                qs = qs.filter(order__created_at__year__gte=year_from)
            if year_to:
                qs = qs.filter(order__created_at__year__lte=year_to)

        return (
            qs.annotate(
                year=ExtractYear("order__created_at"),
                month=ExtractMonth("order__created_at"),
            )
            .values("year", "month")
            .annotate(
                total_orders=Count("order_id", distinct=True),
                total_revenue=Coalesce(
                    Sum(_LINE_REVENUE),
                    Value(Decimal("0.00")),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                ),
                total_items_sold=Coalesce(
                    Sum("quantity"),
                    Value(0),
                    output_field=IntegerField(),
                ),
            )
            .order_by("-year", "-month")
        )

    @staticmethod
    def revenue_summary(
        date_from: datetime.date | None = None,
        date_to: datetime.date | None = None,
    ) -> dict:
        """
        Return a single aggregate dict for the KPI dashboard.

        Queries directly from ``SalesOrder`` (no items join) because only
        order-level totals are needed here.

        Keys:
            total_revenue – Decimal (0.00 when no orders exist)
            total_orders  – int    (0 when no orders exist)

        Args:
            date_from: Inclusive lower bound on order creation date (optional).
            date_to:   Inclusive upper bound on order creation date (optional).
        """
        from sales.models.order import SalesOrder

        qs = SalesOrder.objects.filter(status__in=_REVENUE_STATUSES)
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)

        return qs.aggregate(
            total_revenue=Coalesce(
                Sum("total_amount"),
                Value(Decimal("0.00")),
                output_field=DecimalField(max_digits=16, decimal_places=2),
            ),
            total_orders=Coalesce(
                Count("id"),
                Value(0),
                output_field=IntegerField(),
            ),
        )


class StockReportQuerySet:
    """
    Query builder for product and inventory-related reports.

    ``low_stock_products`` queries from ``InventoryRecord`` (one row per product).
    ``top_selling_products`` queries from ``OrderItem`` (fact table).
    """

    @staticmethod
    def low_stock_products(
        threshold: int | None = None,
        category_id: int | None = None,
    ) -> QuerySet:
        """
        Return an annotated QuerySet of active products below their stock threshold.

        When ``threshold`` is supplied, it is used as the filter ceiling for all
        products.  When omitted, each product is compared against its own model-
        level ``reorder_threshold`` field (per-product threshold).

        Each row (via ``.values()``) contains:
            product_id        – int
            product_name      – str
            sku               – str
            category          – str | None
            current_stock     – int
            reorder_threshold – int  (model field value, always)
            stock_deficit     – int  (reorder_threshold − current_stock, ≥ 0)

        Ordered by stock_deficit descending (most critical first).

        Args:
            threshold:   Caller-supplied stock ceiling (optional).
            category_id: Restrict to products in this category PK (optional).
        """
        from products.models.inventory import InventoryRecord

        qs = InventoryRecord.objects.select_related(
            "product", "product__category"
        ).filter(product__is_active=True)

        if threshold is not None:
            qs = qs.filter(quantity_on_hand__lte=threshold)
        else:
            # Default: each product compared against its own reorder threshold.
            qs = qs.filter(quantity_on_hand__lte=F("reorder_threshold"))

        if category_id is not None:
            qs = qs.filter(product__category_id=category_id)

        return (
            qs.annotate(
                product_id=F("product__id"),
                product_name=F("product__name"),
                sku=F("product__sku"),
                category=F("product__category__name"),
                current_stock=F("quantity_on_hand"),
                stock_deficit=ExpressionWrapper(
                    F("reorder_threshold") - F("quantity_on_hand"),
                    output_field=IntegerField(),
                ),
            )
            .values(
                "product_id",
                "product_name",
                "sku",
                "category",
                "current_stock",
                "reorder_threshold",
                "stock_deficit",
            )
            .order_by("-stock_deficit")
        )

    @staticmethod
    def top_selling_products(
        date_from: datetime.date | None = None,
        date_to: datetime.date | None = None,
        category_id: int | None = None,
        limit: int = 10,
        order_by: str = "revenue",
    ) -> QuerySet:
        """
        Return a ValuesQuerySet of active products ranked by sales performance.

        Groups by product (id, name, sku, category) and annotates:
            total_units_sold – SUM(quantity)
            total_revenue    – SUM(quantity × unit_price)

        Args:
            date_from:   Inclusive lower bound on order creation date (optional).
            date_to:     Inclusive upper bound on order creation date (optional).
            category_id: Restrict to products in this category PK (optional).
            limit:       Maximum number of rows returned (applied as LIMIT).
            order_by:    ``"revenue"`` → sort by total_revenue desc.
                         ``"units"``   → sort by total_units_sold desc.
        """
        from sales.models.order_item import OrderItem

        qs = OrderItem.objects.filter(
            order__status__in=_REVENUE_STATUSES,
            product__isnull=False,
            product__is_active=True,
        )

        if date_from:
            qs = qs.filter(order__created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(order__created_at__date__lte=date_to)
        if category_id is not None:
            qs = qs.filter(product__category_id=category_id)

        sort_field = (
            "-total_revenue" if order_by == "revenue" else "-total_units_sold"
        )

        return (
            qs.values(
                product_id=F("product__id"),
                product_name=F("product__name"),
                sku=F("product__sku"),
                category=F("product__category__name"),
            )
            .annotate(
                total_units_sold=Coalesce(
                    Sum("quantity"),
                    Value(0),
                    output_field=IntegerField(),
                ),
                total_revenue=Coalesce(
                    Sum(_LINE_REVENUE),
                    Value(Decimal("0.00")),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                ),
            )
            .order_by(sort_field)[:limit]
        )

    @staticmethod
    def out_of_stock_count() -> int:
        """
        Return the count of active products with zero units on hand.

        Used by the dashboard KPI for the out-of-stock card.
        """
        from products.models.inventory import InventoryRecord

        return InventoryRecord.objects.filter(
            product__is_active=True,
            quantity_on_hand=0,
        ).count()
