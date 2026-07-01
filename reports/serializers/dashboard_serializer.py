"""
Dashboard statistics serializer.

DashboardStatsSerializer — shapes the outgoing KPI statistics for the
management dashboard endpoint.  No filter serializer is needed here as
the dashboard returns a fixed set of pre-computed metrics.
"""

from rest_framework import serializers


class _TopProductSerializer(serializers.Serializer):
    """Nested serializer for the top-products list inside DashboardStatsSerializer."""

    product_id = serializers.IntegerField(read_only=True)
    product_name = serializers.CharField(read_only=True)
    total_revenue = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
    total_units_sold = serializers.IntegerField(read_only=True)


class DashboardStatsSerializer(serializers.Serializer):
    """
    Output shape for the dashboard statistics endpoint.

    The data object returned by DashboardService.get_dashboard_stats() must
    contain keys matching each declared field below.
    """

    # Revenue KPIs
    total_revenue_all_time = serializers.DecimalField(
        max_digits=16, decimal_places=2, read_only=True
    )
    total_revenue_current_month = serializers.DecimalField(
        max_digits=16, decimal_places=2, read_only=True
    )

    # Order KPIs
    total_orders_all_time = serializers.IntegerField(read_only=True)
    total_orders_current_month = serializers.IntegerField(read_only=True)

    # Stock KPIs
    low_stock_product_count = serializers.IntegerField(read_only=True)
    out_of_stock_product_count = serializers.IntegerField(read_only=True)

    # Top products this month (nested list)
    top_products_current_month = _TopProductSerializer(many=True, read_only=True)
