"""
Report domain exceptions.

All exceptions subclass rest_framework.exceptions.APIException so they are
caught by DRF's exception handler and returned in the standard error envelope.
"""

from rest_framework.exceptions import APIException
from rest_framework import status


class ReportDateRangeError(APIException):
    """
    Raised when a requested date range is invalid.

    Examples:
        - date_from is after date_to.
        - The requested range exceeds the maximum allowed lookback window.
        - Both date and date_from/date_to are provided simultaneously.
    """

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "The requested date range is invalid."
    default_code = "invalid_date_range"


class ReportYearMonthRangeError(APIException):
    """
    Raised when a requested year/month combination is invalid.

    Examples:
        - month is provided without year.
        - year_from is greater than year_to.
    """

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "The requested year/month range is invalid."
    default_code = "invalid_year_month_range"


class InvalidReportTypeError(APIException):
    """
    Raised when an unrecognised report_type is requested on the export endpoint.
    """

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "The requested report type is not supported."
    default_code = "invalid_report_type"


class UnsupportedExportFormatError(APIException):
    """
    Raised when an unsupported export format is requested (not csv/excel/pdf).
    """

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "The requested export format is not supported."
    default_code = "unsupported_export_format"


class ReportGenerationError(APIException):
    """
    Raised when an unexpected error occurs during report generation or export.
    """

    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = "An error occurred while generating the report."
    default_code = "report_generation_error"
