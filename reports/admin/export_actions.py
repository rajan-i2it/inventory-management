"""
Django admin export actions for the reports application.

These are standalone action functions compatible with Django admin's
action system.  Add them to any ModelAdmin.actions list to enable
one-click CSV export from the admin change list.

Usage example (in sales/admin/order_admin.py):

    from reports.admin.export_actions import export_selected_as_csv

    class SalesOrderAdmin(admin.ModelAdmin):
        actions = [..., export_selected_as_csv]
"""

from __future__ import annotations

import csv
import io

from django.contrib import admin, messages
from django.http import HttpResponse


def export_selected_as_csv(modeladmin, request, queryset):
    """
    Export the selected queryset rows as a UTF-8 CSV download.

    Columns are derived from the model's concrete fields.  The BOM
    (``\\ufeff``) is written first so Excel opens the file correctly
    without a manual encoding step.

    Compatible with: Django admin change-list action interface.
    """
    model = queryset.model
    fields = [f.name for f in model._meta.concrete_fields]
    data = list(queryset.values(*fields))

    if not data:
        modeladmin.message_user(
            request,
            "No records were selected for export.",
            level=messages.WARNING,
        )
        return

    filename = f"{model.__name__.lower()}_export.csv"
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(data)

    response = HttpResponse(
        output.getvalue().encode("utf-8-sig"),
        content_type="text/csv; charset=utf-8",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


export_selected_as_csv.short_description = "Export selected records as CSV"  # type: ignore[attr-defined]


def export_low_stock_as_csv(modeladmin, request, queryset):
    """
    Export low-stock products as a CSV download.

    Calls the reports service layer so that the same business rules
    (default threshold, deficit calculation) apply in both the API
    and the admin.

    Attach to ``InventoryRecordAdmin`` or ``ProductAdmin``.
    """
    from reports.services.low_stock_service import LowStockService

    data = list(LowStockService.get_low_stock_report(filters={}))

    if not data:
        modeladmin.message_user(
            request,
            "No low-stock products found with the current threshold settings.",
            level=messages.INFO,
        )
        return

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=list(data[0].keys()),
        extrasaction="ignore",
    )
    writer.writeheader()
    writer.writerows(data)

    response = HttpResponse(
        output.getvalue().encode("utf-8-sig"),
        content_type="text/csv; charset=utf-8",
    )
    response["Content-Disposition"] = 'attachment; filename="low_stock_report.csv"'
    return response


export_low_stock_as_csv.short_description = "Export low-stock report as CSV"  # type: ignore[attr-defined]
