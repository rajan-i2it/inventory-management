"""
Monthly sales report serializers.

MonthlySalesFilterSerializer  — validates incoming query parameters (year / month range).
MonthlySalesReportSerializer  — shapes the outgoing monthly sales data per row.
"""

from rest_framework import serializers

from reports.validators.report_validator import ReportValidator


class MonthlySalesFilterSerializer(serializers.Serializer):
    """
    Query parameter validator for the monthly sales report endpoint.

    Accepted filters:
        year      — filter results to a single calendar year (e.g. 2025).
        month     — filter results to a single month (1–12); requires year.
        year_from — inclusive start year for a multi-year range.
        year_to   — inclusive end year for a multi-year range.

    Cross-field validation (year_from ≤ year_to, month requires year) is
    delegated to ReportValidator.validate_year_month_range().
    """

    year = serializers.IntegerField(required=False, min_value=2000, max_value=9999)
    month = serializers.IntegerField(required=False, min_value=1, max_value=12)
    year_from = serializers.IntegerField(required=False, min_value=2000, max_value=9999)
    year_to = serializers.IntegerField(required=False, min_value=2000, max_value=9999)

    def validate(self, attrs: dict) -> dict:
        ReportValidator.validate_year_month_range(attrs)
        return attrs


class MonthlySalesReportSerializer(serializers.Serializer):
    """
    Output shape for a single row in the monthly sales report.

    Each row represents one calendar month.  Fields are annotated by the
    selector layer (SalesReportSelector / SalesReportQuerySet).
    """

    year = serializers.IntegerField(read_only=True)
    month = serializers.IntegerField(read_only=True)
    month_label = serializers.CharField(read_only=True)
    total_orders = serializers.IntegerField(read_only=True)
    total_revenue = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
    total_items_sold = serializers.IntegerField(read_only=True)
    average_order_value = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
