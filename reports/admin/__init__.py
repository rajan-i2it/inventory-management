"""
Reports admin package.

The reports application has no Django models of its own — it reads data
from sales and products models via the selector/queryset layer.

This package provides reusable Django admin action functions that can
be plugged into any ModelAdmin in the project:

    from reports.admin import export_selected_as_csv, export_low_stock_as_csv

    class SalesOrderAdmin(admin.ModelAdmin):
        actions = [export_selected_as_csv]

    class ProductAdmin(admin.ModelAdmin):
        actions = [export_low_stock_as_csv]
"""

from reports.admin.export_actions import export_low_stock_as_csv, export_selected_as_csv

__all__ = ["export_selected_as_csv", "export_low_stock_as_csv"]
