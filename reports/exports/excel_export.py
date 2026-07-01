"""
Excel report exporter.

Generates an .xlsx workbook from a list of dicts and returns a
downloadable HttpResponse.

Dependency: openpyxl>=3.1.0  (listed in requirements.txt)

Workbook features:
  - Bold dark-blue header row with white text.
  - Freeze pane on row 2 so the header stays visible while scrolling.
  - Auto-adjusted column widths (capped at 50 characters).
  - Native Python types written for numbers/dates so Excel sorts correctly.
"""

from __future__ import annotations

import io

from django.http import HttpResponse

from reports.exceptions.report_exceptions import ReportGenerationError


class ExcelExporter:
    """
    Converts a list of report-row dicts into a downloadable .xlsx response.

    Called by ExportService:
        response = ExcelExporter.export(data=rows, filename="daily-sales_2025-01-15.xlsx")
    """

    CONTENT_TYPE = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    @staticmethod
    def export(data: list[dict], filename: str) -> HttpResponse:
        """
        Build an HttpResponse containing an Excel workbook.

        Args:
            data:     Non-empty list of dicts — all rows must share the same keys.
            filename: Value for the Content-Disposition attachment header.

        Returns:
            HttpResponse ready to be returned directly from a Django view.

        Raises:
            ImportError:           When openpyxl is not installed.
            ReportGenerationError: When ``data`` is empty.
        """
        if not data:
            raise ReportGenerationError(detail="No data available to export.")

        wb = ExcelExporter._build_workbook(data)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(buffer.getvalue(), content_type=ExcelExporter.CONTENT_TYPE)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    @staticmethod
    def _build_workbook(data: list[dict]):
        """
        Create an openpyxl Workbook from the report data.

        Header row:  bold, dark-blue background, white text, centred.
        Data rows:   values written as native Python types (int, float, str).
        Freeze pane: row 2 (header always visible).
        Column widths auto-fitted, capped at 50 characters.

        Args:
            data: Non-empty list of dicts.

        Returns:
            ``openpyxl.Workbook`` instance ready for ``wb.save()``.
        """
        try:
            import openpyxl
            from openpyxl.styles import Alignment, Font, PatternFill
            from openpyxl.utils import get_column_letter
        except ImportError as exc:
            raise ImportError(
                "openpyxl is required for Excel export. "
                "Install it with: pip install openpyxl"
            ) from exc

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Report"

        fieldnames = list(data[0].keys())
        header_labels = [key.replace("_", " ").title() for key in fieldnames]

        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1A4F7A", end_color="1A4F7A", fill_type="solid")
        header_align = Alignment(horizontal="center", vertical="center")

        # Write header row
        for col_idx, label in enumerate(header_labels, 1):
            cell = ws.cell(row=1, column=col_idx, value=label)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_align

        # Write data rows — coerce Decimal → float so Excel treats them as numbers
        for row_idx, row_dict in enumerate(data, 2):
            for col_idx, key in enumerate(fieldnames, 1):
                value = row_dict.get(key)
                if hasattr(value, "__float__") and not isinstance(value, (int, float)):
                    value = float(value)
                ws.cell(row=row_idx, column=col_idx, value=value)

        # Auto-fit column widths
        for col_idx, _ in enumerate(fieldnames, 1):
            col_letter = get_column_letter(col_idx)
            max_length = max(
                len(str(ws.cell(row=r, column=col_idx).value or ""))
                for r in range(1, ws.max_row + 1)
            )
            ws.column_dimensions[col_letter].width = min(max_length + 4, 50)

        # Freeze header row
        ws.freeze_panes = "A2"

        return wb
