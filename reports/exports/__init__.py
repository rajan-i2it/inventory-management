"""
Reports exports package.

Exporter classes convert report data into downloadable file responses.

  CSVExporter   — generates text/csv           (stdlib only, no extra deps)
  ExcelExporter — generates .xlsx              (requires: openpyxl)
  PDFExporter   — generates application/pdf    (requires: reportlab)

All exporters expose a single static method:
    ExporterClass.export(data: list[dict], filename: str) -> HttpResponse
"""

from reports.exports.csv_export import CSVExporter
from reports.exports.excel_export import ExcelExporter
from reports.exports.pdf_export import PDFExporter

__all__ = ["CSVExporter", "ExcelExporter", "PDFExporter"]
