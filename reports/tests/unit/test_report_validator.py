"""
Unit tests for ReportValidator.

Pure-logic tests — no database access required.
Each test verifies one validation rule in isolation.
"""

from __future__ import annotations

import datetime

import pytest
from rest_framework.exceptions import ValidationError

from reports.exceptions.report_exceptions import InvalidReportTypeError
from reports.validators.report_validator import ReportValidator

# ---------------------------------------------------------------------------
# validate_date_range
# ---------------------------------------------------------------------------


class TestValidateDateRange:
    """Tests for ReportValidator.validate_date_range()."""

    def test_empty_attrs_passes(self):
        ReportValidator.validate_date_range({})  # must not raise

    def test_only_date_from_and_date_to_passes(self):
        attrs = {
            "date_from": datetime.date(2025, 1, 1),
            "date_to": datetime.date(2025, 1, 31),
        }
        ReportValidator.validate_date_range(attrs)  # must not raise

    def test_only_date_passes(self):
        attrs = {"date": datetime.date(2025, 6, 15)}
        ReportValidator.validate_date_range(attrs)  # must not raise

    def test_date_combined_with_date_from_raises(self):
        attrs = {
            "date": datetime.date(2025, 1, 1),
            "date_from": datetime.date(2025, 1, 1),
        }
        with pytest.raises(ValidationError) as exc_info:
            ReportValidator.validate_date_range(attrs)
        assert "date" in exc_info.value.detail

    def test_date_combined_with_date_to_raises(self):
        attrs = {
            "date": datetime.date(2025, 1, 1),
            "date_to": datetime.date(2025, 1, 31),
        }
        with pytest.raises(ValidationError):
            ReportValidator.validate_date_range(attrs)

    def test_date_from_after_date_to_raises(self):
        attrs = {
            "date_from": datetime.date(2025, 2, 1),
            "date_to": datetime.date(2025, 1, 1),
        }
        with pytest.raises(ValidationError) as exc_info:
            ReportValidator.validate_date_range(attrs)
        assert "date_from" in exc_info.value.detail

    def test_same_date_from_and_date_to_passes(self):
        attrs = {
            "date_from": datetime.date(2025, 1, 15),
            "date_to": datetime.date(2025, 1, 15),
        }
        ReportValidator.validate_date_range(attrs)  # must not raise

    def test_range_exceeding_730_days_raises(self):
        attrs = {
            "date_from": datetime.date(2020, 1, 1),
            "date_to": datetime.date(2022, 3, 1),  # >730 days
        }
        with pytest.raises(ValidationError) as exc_info:
            ReportValidator.validate_date_range(attrs)
        assert "date_to" in exc_info.value.detail

    def test_range_exactly_730_days_passes(self):
        start = datetime.date(2023, 1, 1)
        end = start + datetime.timedelta(days=730)
        ReportValidator.validate_date_range({"date_from": start, "date_to": end})


# ---------------------------------------------------------------------------
# validate_year_month_range
# ---------------------------------------------------------------------------


class TestValidateYearMonthRange:
    """Tests for ReportValidator.validate_year_month_range()."""

    def test_empty_attrs_passes(self):
        ReportValidator.validate_year_month_range({})

    def test_year_only_passes(self):
        ReportValidator.validate_year_month_range({"year": 2025})

    def test_year_and_month_passes(self):
        ReportValidator.validate_year_month_range({"year": 2025, "month": 6})

    def test_month_without_year_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            ReportValidator.validate_year_month_range({"month": 6})
        assert "month" in exc_info.value.detail

    def test_year_combined_with_year_from_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            ReportValidator.validate_year_month_range(
                {"year": 2025, "year_from": 2023}
            )
        assert "year" in exc_info.value.detail

    def test_year_combined_with_year_to_raises(self):
        with pytest.raises(ValidationError):
            ReportValidator.validate_year_month_range(
                {"year": 2025, "year_to": 2025}
            )

    def test_year_from_after_year_to_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            ReportValidator.validate_year_month_range(
                {"year_from": 2025, "year_to": 2023}
            )
        assert "year_from" in exc_info.value.detail

    def test_valid_year_range_passes(self):
        ReportValidator.validate_year_month_range(
            {"year_from": 2023, "year_to": 2025}
        )


# ---------------------------------------------------------------------------
# validate_report_type
# ---------------------------------------------------------------------------

_VALID_TYPES: frozenset[str] = frozenset(
    {"daily-sales", "monthly-sales", "low-stock", "top-selling"}
)


class TestValidateReportType:
    """Tests for ReportValidator.validate_report_type()."""

    def test_valid_type_does_not_raise(self):
        ReportValidator.validate_report_type("daily-sales", _VALID_TYPES)

    def test_all_valid_types_pass(self):
        for report_type in _VALID_TYPES:
            ReportValidator.validate_report_type(report_type, _VALID_TYPES)

    def test_invalid_type_raises_invalid_report_type_error(self):
        with pytest.raises(InvalidReportTypeError):
            ReportValidator.validate_report_type("unknown-report", _VALID_TYPES)

    def test_empty_string_raises(self):
        with pytest.raises(InvalidReportTypeError):
            ReportValidator.validate_report_type("", _VALID_TYPES)

    def test_wrong_casing_raises(self):
        with pytest.raises(InvalidReportTypeError):
            ReportValidator.validate_report_type("Daily-Sales", _VALID_TYPES)
