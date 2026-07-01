"""
Top selling products report serializers.

TopSellingFilterSerializer   — validates incoming query parameters.
TopSellingProductSerializer  — shapes the outgoing top-selling product data per row.
"""

from rest_framework import serializers

from reports.validators.report_validator import ReportValidator

_ORDER_BY_CHOICES = ["revenue", "units"]


class TopSellingFilterSerializer(serializers.Serializer):
    """
    Query parameter validator for the top selling products report endpoint.

    Accepted filters:
        date_from   — inclusive start date of the sales window.
        date_to     — inclusive end date of the sales window.
        category_id — restrict ranking to products in one category.
        limit       — maximum number of products to return (default 10, max 100).
        order_by    — ranking criterion: "revenue" (default) or "units".
    """

    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    category_id = serializers.IntegerField(required=False)
    limit = serializers.IntegerField(required=False, default=10, min_value=1, max_value=100)
    order_by = serializers.ChoiceField(
        choices=_ORDER_BY_CHOICES,
        required=False,
        default="revenue",
    )

    def validate(self, attrs: dict) -> dict:
        ReportValidator.validate_date_range(attrs)
        return attrs


class TopSellingProductSerializer(serializers.Serializer):
    """
    Output shape for a single row in the top selling products report.

    Each row represents one product ranked by sales performance.  Fields
    are annotated by the selector layer (StockReportSelector / StockReportQuerySet).
    """

    rank = serializers.IntegerField(read_only=True)
    product_id = serializers.IntegerField(read_only=True)
    product_name = serializers.CharField(read_only=True)
    sku = serializers.CharField(read_only=True)
    category = serializers.CharField(read_only=True)
    total_units_sold = serializers.IntegerField(read_only=True)
    total_revenue = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
