"""
Low stock products report serializers.

LowStockFilterSerializer   — validates incoming query parameters (threshold / category).
LowStockProductSerializer  — shapes the outgoing low-stock product data per row.
"""

from rest_framework import serializers


class LowStockFilterSerializer(serializers.Serializer):
    """
    Query parameter validator for the low stock report endpoint.

    Accepted filters:
        threshold   — override the default reorder threshold (must be ≥ 0).
        category_id — restrict results to products in a specific category.
    """

    threshold = serializers.IntegerField(required=False, min_value=0)
    category_id = serializers.IntegerField(required=False)


class LowStockProductSerializer(serializers.Serializer):
    """
    Output shape for a single row in the low stock products report.

    Each row represents one product whose current inventory level is at
    or below the threshold.  Fields are supplied by the selector layer
    (StockReportSelector / StockReportQuerySet).
    """

    product_id = serializers.IntegerField(read_only=True)
    product_name = serializers.CharField(read_only=True)
    sku = serializers.CharField(read_only=True)
    category = serializers.CharField(read_only=True)
    current_stock = serializers.IntegerField(read_only=True)
    reorder_threshold = serializers.IntegerField(read_only=True)
    stock_deficit = serializers.IntegerField(read_only=True)
