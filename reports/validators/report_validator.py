"""
Report validators.

Stateless validation helpers called from serializers (and from the service
layer for path-parameter validation).  All methods raise DRF exceptions so
errors surface in the standard API error envelope automatically.
"""

from __future__ import annotations

import datetime

from rest_framework.exceptions import ValidationError

from reports.exceptions.report_exceptions import InvalidReportTypeError

# Maximum allowed date range a caller may request in a single report query.
# Prevents accidental or malicious full-table scans.
_MAX_DATE_RANGE_DAYS: int = 730  # 2 years


class ReportValidator:
    """
    Validation helpers for report query parameters.

    - validate_date_range        → called from filter serializers (date filters).
    - validate_year_month_range  → called from filter serializers (year/month filters).
    - validate_report_type       → called from ExportService (path parameter).
    """

    @staticmethod
    def validate_date_range(attrs: dict) -> None:
        """
        Ensure date-range filters are logically consistent.

        Rules:
            1. ``date`` is mutually exclusive with ``date_from`` / ``date_to``.
            2. ``date_from`` must be ≤ ``date_to`` when both are present.
            3. The span between ``date_from`` and ``date_to`` must not exceed
               ``_MAX_DATE_RANGE_DAYS`` (protection against full-table scans).

        Args:
            attrs: Partial validated-data dict produced by a DRF serializer.
                   Expected keys (all optional): ``date``, ``date_from``, ``date_to``.

        Raises:
            ValidationError: Raised with a field-keyed error dict so DRF returns
                             the message next to the offending query parameter.
        """
        date: datetime.date | None = attrs.get("date")
        date_from: datetime.date | None = attrs.get("date_from")
        date_to: datetime.date | None = attrs.get("date_to")

        # Rule 1 – mutual exclusivity
        if date and (date_from or date_to):
            raise ValidationError(
                {
                    "date": (
                        "'date' cannot be combined with 'date_from' or 'date_to'. "
                        "Use either an exact date or a date range."
                    )
                }
            )

        # Rule 2 – logical order
        if date_from and date_to and date_from > date_to:
            raise ValidationError(
                {"date_from": "'date_from' must be on or before 'date_to'."}
            )

        # Rule 3 – maximum window
        if date_from and date_to:
            delta: int = (date_to - date_from).days
            if delta > _MAX_DATE_RANGE_DAYS:
                raise ValidationError(
                    {
                        "date_to": (
                            f"The requested date range spans {delta} days. "
                            f"The maximum allowed range is {_MAX_DATE_RANGE_DAYS} days."
                        )
                    }
                )

    @staticmethod
    def validate_year_month_range(attrs: dict) -> None:
        """
        Ensure year / month filters are logically consistent.

        Rules:
            1. ``month`` requires ``year`` to be present.
            2. ``year`` is mutually exclusive with ``year_from`` / ``year_to``.
            3. ``year_from`` must be ≤ ``year_to`` when both are present.

        Args:
            attrs: Partial validated-data dict produced by a DRF serializer.
                   Expected keys (all optional): ``year``, ``month``,
                   ``year_from``, ``year_to``.

        Raises:
            ValidationError: Raised with a field-keyed error dict.
        """
        year: int | None = attrs.get("year")
        month: int | None = attrs.get("month")
        year_from: int | None = attrs.get("year_from")
        year_to: int | None = attrs.get("year_to")

        # Rule 1 – month requires year
        if month and not year:
            raise ValidationError(
                {"month": "'month' requires 'year' to also be provided."}
            )

        # Rule 2 – year is mutually exclusive with year_from / year_to
        if year and (year_from or year_to):
            raise ValidationError(
                {
                    "year": (
                        "'year' cannot be combined with 'year_from' or 'year_to'. "
                        "Use either a single year or a year range."
                    )
                }
            )

        # Rule 3 – logical order
        if year_from and year_to and year_from > year_to:
            raise ValidationError(
                {"year_from": "'year_from' must be less than or equal to 'year_to'."}
            )

    @staticmethod
    def validate_report_type(report_type: str, valid_types: frozenset[str]) -> None:
        """
        Ensure the ``report_type`` URL path parameter names a supported report.

        Called from ``ExportService`` after the URL is resolved but before any
        data retrieval begins, so an invalid type is rejected cheaply.

        Args:
            report_type: The ``<str:report_type>`` path parameter captured by
                         the URL dispatcher (e.g. ``"daily-sales"``).
            valid_types: Frozenset of allowed report-type strings defined in
                         ``ExportService._VALID_REPORT_TYPES``.

        Raises:
            InvalidReportTypeError: When ``report_type`` is not in ``valid_types``.
                                    This is a DRF ``APIException`` (HTTP 400) so
                                    the global handler wraps it in the error envelope.
        """
        if report_type not in valid_types:
            raise InvalidReportTypeError(
                detail=(
                    f"'{report_type}' is not a valid report type. "
                    f"Choose one of: {', '.join(sorted(valid_types))}."
                )
            )
