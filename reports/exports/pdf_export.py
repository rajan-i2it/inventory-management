"""
PDF report exporter.

Generates a landscape A4 PDF from a list of dicts and returns a
downloadable HttpResponse.

Dependency: reportlab>=4.0.0  (listed in requirements.txt)

PDF features:
  - Report title derived from the filename (e.g. "daily-sales" → "Daily Sales").
  - Generation timestamp in the subtitle.
  - Table with a dark-blue header row and white bold text.
  - Alternating grey / white row backgrounds for readability.
  - Light grey grid lines.
  - Header row repeated on every page (repeatRows=1).
"""

from __future__ import annotations

import io

from django.http import HttpResponse
from django.utils import timezone

from reports.exceptions.report_exceptions import ReportGenerationError


class PDFExporter:
    """
    Converts a list of report-row dicts into a downloadable PDF response.

    Called by ExportService:
        response = PDFExporter.export(data=rows, filename="daily-sales_2025-01-15.pdf")
    """

    CONTENT_TYPE = "application/pdf"

    @staticmethod
    def export(data: list[dict], filename: str) -> HttpResponse:
        """
        Build an HttpResponse containing a landscape A4 PDF document.

        Args:
            data:     Non-empty list of dicts — all rows must share the same keys.
            filename: Used for both the Content-Disposition header and the
                      report title shown at the top of the PDF.

        Returns:
            HttpResponse ready to be returned directly from a Django view.

        Raises:
            ImportError:           When reportlab is not installed.
            ReportGenerationError: When ``data`` is empty.
        """
        if not data:
            raise ReportGenerationError(detail="No data available to export.")

        # Derive a human-readable title from the filename.
        # "daily-sales_2025-01-15.pdf" → "Daily Sales"
        stem = filename.rsplit(".", 1)[0]          # strip extension
        report_slug = stem.rsplit("_", 1)[0]       # strip date stamp
        title = report_slug.replace("-", " ").title()

        pdf_bytes = PDFExporter._build_pdf(data, title)

        response = HttpResponse(pdf_bytes, content_type=PDFExporter.CONTENT_TYPE)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    @staticmethod
    def _build_pdf(data: list[dict], title: str) -> bytes:
        """
        Render the report data into a PDF byte string using reportlab.

        Layout (landscape A4):
            Title paragraph
            Subtitle with generation timestamp
            Data table (header repeated per page, alternating row colours)

        Args:
            data:  Non-empty list of dicts.
            title: Report title shown at the top of the document.

        Returns:
            Raw PDF content as ``bytes``.
        """
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib.units import inch
            from reportlab.platypus import (
                Paragraph,
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
            )
        except ImportError as exc:
            raise ImportError(
                "reportlab is required for PDF export. "
                "Install it with: pip install reportlab"
            ) from exc

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            rightMargin=0.5 * inch,
            leftMargin=0.5 * inch,
            topMargin=0.6 * inch,
            bottomMargin=0.5 * inch,
        )

        styles = getSampleStyleSheet()
        elements = []

        # Title and subtitle
        elements.append(Paragraph(title, styles["Title"]))
        generated_at = timezone.localtime().strftime("%d %b %Y, %I:%M %p")
        elements.append(Paragraph(f"Generated: {generated_at}", styles["Normal"]))
        elements.append(Spacer(1, 14))

        # Build table rows
        fieldnames = list(data[0].keys())
        header_row = [key.replace("_", " ").title() for key in fieldnames]
        table_rows = [header_row] + [
            [str(row.get(key, "")) for key in fieldnames] for row in data
        ]

        table = Table(table_rows, repeatRows=1)

        # Base style
        style_commands = [
            # Header
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A4F7A")),
            ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
            ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",   (0, 0), (-1, 0), 10),
            # Data rows
            ("FONTNAME",   (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE",   (0, 1), (-1, -1), 9),
            # Grid
            ("GRID",       (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
            # Padding
            ("ALIGN",      (0, 0), (-1, -1), "LEFT"),
            ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING",   (0, 0), (-1, -1), 6),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
        ]

        # Alternating background on even data rows (row index 2, 4, 6 …)
        for row_idx in range(2, len(table_rows), 2):
            style_commands.append(
                ("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#F5F5F5"))
            )

        table.setStyle(TableStyle(style_commands))
        elements.append(table)

        doc.build(elements)
        buffer.seek(0)
        return buffer.read()
