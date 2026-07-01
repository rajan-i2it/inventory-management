"""
Reports application configuration.

Responsible for:
- Daily Sales Reports      (revenue and order counts grouped by date)
- Monthly Sales Reports    (revenue and order counts grouped by month)
- Low Stock Products       (products below reorder threshold)
- Top Selling Products     (products ranked by units sold or revenue)
- Dashboard Statistics     (high-level KPIs for the management dashboard)
- Export Features          (CSV / Excel / PDF — future)

Architecture:
  API Layer → Serializer Layer → Service Layer → Selector Layer
  → Custom QuerySets → Models (sales / products)

No business logic lives in views or serializers.
All read queries are encapsulated in selectors and custom QuerySet classes.
"""

from django.apps import AppConfig


class ReportsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "reports"
    verbose_name = "Reports"
