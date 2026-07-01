"""
Export service.

Single responsibility: convert a report's data into a downloadable file response.

Business rules owned here:
  - report_type validation (path parameter).
  - Exporter class dispatch based on the requested format.
  - Filename generation (report_type + date stamp + extension).
  - No ORM access, no serializer logic.

Export formats:
  csv   → CSVExporter  (stdlib only — always available)
  excel → ExcelExporter (requires openpyxl)
  pdf   → PDFExporter  (requires reportlab)
"""

from __future__ import annotations

from django.http import HttpResponse
from django.utils import timezone

from reports.exceptions.report_exceptions import UnsupportedExportFormatError
from reports.validators.report_validator import ReportValidator

_VALID_REPORT_TYPES: frozenset[str] = frozenset(
    ["daily-sales", "monthly-sales", "low-stock", "top-selling"]
)

_VALID_FORMATS: frozenset[str] = frozenset(["csv", "excel", "pdf"])

# Maps format strings to their file extension (excel → .xlsx, not .excel).
_FORMAT_EXTENSIONS: dict[str, str] = {
    "csv": "csv",
    "excel": "xlsx",
    "pdf": "pdf",
}


class ExportService:
    """Orchestrates report file generation and download responses."""

    @staticmethod
    def export_report(report_type: str, filters: dict) -> HttpResponse:
        """
        Validate, retrieve, and export a report as a downloadable file.

        Steps:
            1. Validate ``report_type`` (raises ``InvalidReportTypeError`` on failure).
            2. Retrieve report data via ``_get_report_data``.
            3. Build a descriptive filename: ``<report_type>_<today>.<ext>``.
            4. Dispatch to the matching exporter class.

        Args:
            report_type: URL path parameter — one of the keys in
                         ``_VALID_REPORT_TYPES``.
            filters:     Validated data from ``ExportFilterSerializer``.
                         Keys: format (default "csv"), date_from, date_to.

        Returns:
            ``HttpResponse`` with file content, correct ``Content-Type``, and
            a ``Content-Disposition: attachment`` header for browser download.

        Raises:
            InvalidReportTypeError:       ``report_type`` is not recognised.
            UnsupportedExportFormatError: ``format`` is not csv / excel / pdf.
        """
        from reports.exports.csv_export import CSVExporter
        from reports.exports.excel_export import ExcelExporter
        from reports.exports.pdf_export import PDFExporter

        # Step 1 – validate the path parameter.
        ReportValidator.validate_report_type(report_type, _VALID_REPORT_TYPES)

        export_format: str = filters.get("format", "csv")

        if export_format not in _VALID_FORMATS:
            raise UnsupportedExportFormatError()

        # Step 2 – retrieve data.
        data: list[dict] = ExportService._get_report_data(report_type, filters)

        # Step 3 – build filename.
        today_str: str = timezone.localdate().isoformat()
        extension: str = _FORMAT_EXTENSIONS[export_format]
        filename: str = f"{report_type}_{today_str}.{extension}"

        # Step 4 – dispatch to the correct exporter.
        _exporters = {
            "csv": CSVExporter,
            "excel": ExcelExporter,
            "pdf": PDFExporter,
        }
        return _exporters[export_format].export(data=data, filename=filename)

    @staticmethod
    def _get_report_data(report_type: str, filters: dict) -> list[dict]:
        """
        Retrieve report rows for the given ``report_type``.

        Delegates to the matching service class so that all business rules
        (default date windows, rank injection, etc.) are applied consistently
        whether the data is viewed in the API or exported.

        Args:
            report_type: A key already validated to exist in ``_VALID_REPORT_TYPES``.
            filters:     The same filter dict passed to ``export_report``.

        Returns:
            ``list[dict]`` — always materialised so exporters receive a plain
            Python structure with no lazy ORM evaluation.
        """
        from reports.services.daily_sales_service import DailySalesService
        from reports.services.low_stock_service import LowStockService
        from reports.services.monthly_sales_service import MonthlySalesService
        from reports.services.top_selling_service import TopSellingService

        _dispatcher = {
            "daily-sales": DailySalesService.get_daily_sales_report,
            "monthly-sales": MonthlySalesService.get_monthly_sales_report,
            "low-stock": LowStockService.get_low_stock_report,
            "top-selling": TopSellingService.get_top_selling_products,
        }

        return list(_dispatcher[report_type](filters))
