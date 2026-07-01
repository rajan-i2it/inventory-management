"""
Reports permissions package.

Custom DRF permission classes for the reports domain.
"""

from reports.permissions.report_permissions import IsReportViewer

__all__ = ["IsReportViewer"]
