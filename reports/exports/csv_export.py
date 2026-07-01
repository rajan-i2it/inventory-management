"""
CSV report exporter.

Generates a CSV response from a list of dicts.
No third-party dependencies — uses the Python standard library only.

UTF-8 BOM (\\ufeff) is prepended so Microsoft Excel auto-detects the
encoding without a manual import wizard step.
"""

from __future__ import annotations

import csv
import io

from django.http import HttpResponse

from reports.exceptions.report_exceptions import ReportGenerationError


class CSVExporter:
    """
    Converts a list of report-row dicts into a downloadable CSV response.

    Called by ExportService:
        response = CSVExporter.export(data=rows, filename="daily-sales_2025-01-15.csv")
    """

    CONTENT_TYPE = "text/csv"

    @staticmethod
    def export(data: list[dict], filename: str) -> HttpResponse:
        """
        Build an HttpResponse containing a UTF-8 CSV file.

        Args:
            data:     Non-empty list of dicts — all rows must share the same keys.
                      Keys from the first dict are used as column headers.
            filename: Value for the Content-Disposition attachment header.

        Returns:
            HttpResponse ready to be returned directly from a Django view.

        Raises:
            ReportGenerationError: When ``data`` is empty.
        """
        if not data:
            raise ReportGenerationError(detail="No data available to export.")

        csv_bytes = CSVExporter._build_csv(data).encode("utf-8-sig")

        response = HttpResponse(csv_bytes, content_type=f"{CSVExporter.CONTENT_TYPE}; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    @staticmethod
    def _build_csv(data: list[dict]) -> str:
        """
        Serialise a list of dicts into a CSV string.

        Column order follows the insertion order of the first dict's keys.

        Args:
            data: Non-empty list of dicts.

        Returns:
            CSV string including the header row, using CRLF line terminators
            (RFC 4180 compliant).
        """
        output = io.StringIO()
        fieldnames = list(data[0].keys())

        writer = csv.DictWriter(
            output,
            fieldnames=fieldnames,
            extrasaction="ignore",
            lineterminator="\r\n",
        )
        writer.writeheader()
        writer.writerows(data)

        return output.getvalue()
