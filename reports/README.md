# Reports Application

Analytical and operational reporting module for the Inventory Management System.

---

## Setup

### 1. Register the app

Add `"reports"` to `INSTALLED_APPS` in `config/settings/base.py`:

```python
INSTALLED_APPS = [
    ...
    "reports",
]
```

### 2. Wire the URLs

Add the reports namespace to `config/urls.py` inside `api_v1_urlpatterns`:

```python
path("reports/", include("reports.api.urls", namespace="reports-api")),
```

---

## Architecture

```
API Layer          reports/api/views.py
      ↓
Serializer Layer   reports/serializers/
      ↓
Service Layer      reports/services/
      ↓
Selector Layer     reports/selectors/
      ↓
Custom QuerySets   reports/selectors/querysets.py
      ↓
Models             sales.models / products.models
```

**Views** — thin orchestrators only. Validate request params, call service, return response.

**Serializers** — define input filters (query params) and output shapes. No ORM access.

**Services** — orchestrate report generation and apply business rules. Call selectors.

**Selectors** — read-only. Contain all ORM access. Return QuerySets or annotated data.

**QuerySets** — encapsulate aggregation, group-by, and reusable reporting queries.

---

## Available Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| `GET` | `/api/v1/reports/sales/daily/` | Daily sales report |
| `GET` | `/api/v1/reports/sales/monthly/` | Monthly sales report |
| `GET` | `/api/v1/reports/products/low-stock/` | Low stock products |
| `GET` | `/api/v1/reports/products/top-selling/` | Top selling products |
| `GET` | `/api/v1/reports/dashboard/` | Dashboard KPI statistics |
| `GET` | `/api/v1/reports/export/<report_type>/` | Export report (CSV/Excel/PDF) |

---

## Permissions

All report endpoints require authentication (`IsAuthenticated`).

Access is further restricted by `IsReportViewer` — users must hold a role
that grants reporting access (configurable via `reports/permissions/`).

---

## Export Formats

Planned export support via query parameter `?format=csv|excel|pdf`.

| Exporter | Module |
|----------|--------|
| CSV | `reports/exports/csv_export.py` |
| Excel | `reports/exports/excel_export.py` |
| PDF | `reports/exports/pdf_export.py` |

---

## Running Tests

```bash
pytest reports/
pytest reports/tests/unit/
pytest reports/tests/integration/
pytest reports/tests/api/
```
