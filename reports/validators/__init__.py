"""
Reports validators package.

Domain-specific validation logic for report query parameters.
Validators are called from serializers before data reaches the service layer.
"""

from reports.validators.report_validator import ReportValidator

__all__ = ["ReportValidator"]
