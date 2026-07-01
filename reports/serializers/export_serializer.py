"""
Export filter serializer.

ExportFilterSerializer — validates query parameters for the export endpoint.
Accepted by all report_type variants (daily-sales, monthly-sales, low-stock,
top-selling).
"""

from rest_framework import serializers

from reports.validators.report_validator import ReportValidator

_FORMAT_CHOICES = ["csv", "excel", "pdf"]


class ExportFilterSerializer(serializers.Serializer):
    """
    Query parameter validator for the report export endpoint.

    Accepted filters:
        format    — output format: "csv" (default) | "excel" | "pdf".
        date_from — inclusive start date (where applicable to the report_type).
        date_to   — inclusive end date   (where applicable to the report_type).

    Cross-field date validation is delegated to ReportValidator.
    """

    format = serializers.ChoiceField(
        choices=_FORMAT_CHOICES,
        required=False,
        default="csv",
    )
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)

    def validate(self, attrs: dict) -> dict:
        ReportValidator.validate_date_range(attrs)
        return attrs
