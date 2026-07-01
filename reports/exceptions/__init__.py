"""
Reports exceptions package.

Domain-specific exception classes for the reports application.
All exceptions are DRF APIException subclasses and are returned
in the standard API error envelope by the global exception handler.
"""

from reports.exceptions.report_exceptions import (
    ReportDateRangeError,
    ReportYearMonthRangeError,
    InvalidReportTypeError,
    UnsupportedExportFormatError,
    ReportGenerationError,
)

__all__ = [
    "ReportDateRangeError",
    "ReportYearMonthRangeError",
    "InvalidReportTypeError",
    "UnsupportedExportFormatError",
    "ReportGenerationError",
]
