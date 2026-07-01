"""
Daily sales report serializers.

DailySalesFilterSerializer  — validates incoming query parameters (date range).
DailySalesReportSerializer  — shapes the outgoing daily sales data per row.
"""

from rest_framework import serializers

from reports.validators.report_validator import ReportValidator


class DailySalesFilterSerializer(serializers.Serializer):
    """
    Query parameter validator for the daily sales report endpoint.

    Accepted filters:
        date      — exact date (YYYY-MM-DD); mutually exclusive with date_from/date_to.
        date_from — inclusive start of the date range.
        date_to   — inclusive end of the date range.

    Cross-field validation (date_from ≤ date_to, max range) is delegated
    to ReportValidator.validate_date_range().
    """

    date = serializers.DateField(required=False)
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)

    def validate(self, attrs: dict) -> dict:
        ReportValidator.validate_date_range(attrs)
        return attrs


class DailySalesReportSerializer(serializers.Serializer):
    """
    Output shape for a single row in the daily sales report.

    Each row represents one calendar day.  Fields are annotated by the
    selector layer (SalesReportSelector / SalesReportQuerySet).
    """

    date = serializers.DateField(read_only=True)
    total_orders = serializers.IntegerField(read_only=True)
    total_revenue = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
    total_items_sold = serializers.IntegerField(read_only=True)
    average_order_value = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
