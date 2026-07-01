# Inventory Management System

A production-ready REST API for managing products, inventory, suppliers, and sales orders, built with **Django** and **Django REST Framework**.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Technology Stack](#technology-stack)
3. [Folder Structure](#folder-structure)
4. [Application Responsibilities](#application-responsibilities)
5. [Architecture Patterns](#architecture-patterns)
6. [API Overview](#api-overview)
7. [Development Workflow](#development-workflow)
8. [Environment Configuration](#environment-configuration)
9. [Running Tests](#running-tests)
10. [Coding Standards](#coding-standards)

---

## Project Overview

The Inventory Management System provides a REST API for:

- **User and access management** with JWT authentication and role-based permissions
- **Product catalogue** with hierarchical categories and SKU-based tracking
- **Inventory tracking** with configurable reorder thresholds
- **Supplier management** with multiple contacts per supplier
- **Sales order lifecycle**: Draft → Confirmed → Fulfilled → Cancelled, with automatic inventory reduction on fulfilment

---

## Technology Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.x |
| Framework | Django 4.x |
| API | Django REST Framework 3.x |
| Auth | djangorestframework-simplejwt |
| Database | MySQL 8.x |
| API Docs | drf-spectacular (Swagger/OpenAPI 3.0) |
| Testing | pytest + pytest-django |
| Environment | python-decouple |

---

## Folder Structure

```
inventory_management/           ← project root (where manage.py lives)
│
├── config/                     ← Django project package
│   ├── settings/
│   │   ├── base.py             ← shared settings (all environments)
│   │   ├── development.py      ← local development overrides
│   │   ├── testing.py          ← test-run overrides (SQLite, null logging)
│   │   └── production.py       ← hardened production settings
│   ├── urls.py                 ← root URL configuration
│   ├── asgi.py
│   └── wsgi.py
│
├── accounts/                   ← User, auth, roles
├── products/                   ← Product catalogue + inventory
├── suppliers/                  ← Supplier + contacts
├── sales/                      ← Sales orders + order items
│
├── common/                     ← Shared cross-cutting concerns
│   ├── constants/              ← Application-wide constants
│   ├── exceptions/             ← Base exceptions + global DRF handler
│   ├── permissions/            ← Reusable DRF permission classes
│   ├── middleware/             ← Request logging, audit middleware
│   ├── pagination/             ← Standard pagination class
│   ├── responses/              ← Standardised response builders
│   ├── utils/                  ← General helper functions
│   ├── validators/             ← Shared validator callables
│   └── logging/                ← Logger factory helpers
│
├── logs/                       ← Log files (gitignored, auto-created)
│   ├── application.log
│   ├── error.log
│   └── audit.log
│
├── manage.py
├── requirements.txt
├── pytest.ini
├── .env.example
└── .gitignore
```

### Application-Level Structure (same for all four apps)

```
<app>/
├── admin/                      ← Django admin registrations
├── api/
│   ├── urls.py                 ← API URL patterns (mounted at /api/v1/<app>/)
│   └── views.py                ← DRF APIView subclasses (thin orchestrators)
├── serializers/                ← Input validation & output representation
├── services/                   ← Business logic (write operations)
├── selectors/                  ← Read-only ORM queries
├── validators/                 ← Domain-specific validators
├── permissions/                ← App-specific DRF permission classes
├── exceptions/                 ← Domain exception classes
├── tests/
│   ├── unit/                   ← Service/selector tests (no DB)
│   ├── integration/            ← Full-stack DB tests
│   └── api/                    ← HTTP request/response tests
├── migrations/
├── models/                     ← Model classes + signals
├── apps.py
└── urls.py
```

---

## Application Responsibilities

### `accounts`
| Concern | Responsibility |
|---|---|
| User Management | Create, update, and deactivate user accounts |
| Authentication | JWT login, logout, token refresh |
| Authorization | Role-based access control via `Role` model |
| Password | Secure password change with old-password verification |

**Key models:** `User`, `Role`, `UserProfile`

---

### `products`
| Concern | Responsibility |
|---|---|
| Product Management | CRUD for the product catalogue with SKU-based identification |
| Category Management | Hierarchical categories with parent/child relationships |
| Inventory Tracking | Stock levels, reorder thresholds, manual adjustments |

**Key models:** `Product`, `Category`, `InventoryRecord`

---

### `suppliers`
| Concern | Responsibility |
|---|---|
| Supplier Management | CRUD for supplier organisations |
| Supplier Contacts | Multiple contacts per supplier with a primary contact flag |

**Key models:** `Supplier`, `SupplierContact`

---

### `sales`
| Concern | Responsibility |
|---|---|
| Sales Orders | Full lifecycle management (Draft → Confirmed → Fulfilled → Cancelled) |
| Order Items | Line items linking products, quantities, and price snapshots |
| Inventory Reduction | Atomically decrements stock when an order is fulfilled |

**Key models:** `SalesOrder`, `OrderItem`

---

## Architecture Patterns

### Service / Selector Pattern

All business logic is strictly layered:

```
View  →  Serializer (validate)  →  Service (write)  →  Model
                                →  Selector (read)   →  Model
```

| Layer | Rule |
|---|---|
| **View** | Thin — deserialize, call service/selector, respond |
| **Serializer** | Input validation and output representation only |
| **Service** | All write operations and business workflows |
| **Selector** | All ORM read queries; no business logic |
| **Model** | Field definitions, Meta, `__str__`; no business logic |

### Exception Handling

All domain exceptions extend `rest_framework.exceptions.APIException` and are caught by the global handler in `common.exceptions.handlers.custom_exception_handler`.

All responses follow the envelope:

```json
{
    "success": true | false,
    "message": "Human-readable message",
    "data":   { ... },   // present on success
    "errors": { ... }    // present on error
}
```

### Transactions

All operations that touch multiple tables (e.g. `fulfil_order`) must run inside `django.db.transaction.atomic()`.

---

## API Overview

| Prefix | Application | Example endpoints |
|---|---|---|
| `/api/v1/accounts/` | accounts | `auth/login/`, `users/`, `roles/` |
| `/api/v1/products/` | products | `categories/`, ``, `<pk>/inventory/` |
| `/api/v1/suppliers/` | suppliers | ``, `<pk>/contacts/` |
| `/api/v1/sales/` | sales | `orders/`, `orders/<pk>/fulfil/` |

**API Docs:**
- Swagger UI: `http://localhost:8000/api/schema/swagger-ui/`
- ReDoc: `http://localhost:8000/api/schema/redoc/`

---

## Development Workflow

### 1. Initial Setup

```bash
# Clone the repository
git clone <repo-url>
cd inventory_management

# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env          # Windows
cp .env.example .env            # macOS/Linux
# Edit .env with your local values

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start development server
python manage.py runserver
```

### 2. Settings Management

| Environment | Module |
|---|---|
| Development | `config.settings.development` |
| Testing | `config.settings.testing` |
| Production | `config.settings.production` |

Override via environment variable:
```bash
set DJANGO_SETTINGS_MODULE=config.settings.development   # Windows
export DJANGO_SETTINGS_MODULE=config.settings.development # Linux/macOS
```

### 3. Creating a New Feature

1. **Model** — Define fields in `<app>/models/<model>.py`, add to `models/__init__.py`
2. **Migration** — `python manage.py makemigrations && python manage.py migrate`
3. **Serializer** — Add to `<app>/serializers/`
4. **Service** — Implement business logic in `<app>/services/`
5. **Selector** — Implement read queries in `<app>/selectors/`
6. **View** — Wire up in `<app>/api/views.py`
7. **URL** — Register route in `<app>/api/urls.py`
8. **Tests** — Cover unit, integration, and API layers

---

## Environment Configuration

Copy `.env.example` to `.env` and fill in all values:

```env
SECRET_KEY=your-50-char-secret-key
DEBUG=True
DATABASE_NAME=inventory_management_db
DATABASE_USER=root
DATABASE_PASSWORD=your-db-password
DATABASE_HOST=localhost
DATABASE_PORT=3306
JWT_SECRET=your-jwt-secret
```

> **Never commit `.env` to version control.**

---

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=. --cov-report=html

# Run only unit tests
pytest accounts/tests/unit/

# Run specific test file
pytest accounts/tests/api/test_auth_api.py -v

# Run tests matching a keyword
pytest -k "fulfil"
```

Test configuration is in `pytest.ini`. Testing uses an in-memory SQLite database.

---

## Coding Standards

### General

- Follow [PEP 8](https://peps.python.org/pep-0008/) for all Python code
- Maximum line length: **100 characters**
- Use type hints for all function signatures
- All public functions and classes must have docstrings

### Django / DRF

- **Never** access the ORM directly in views or serializers — use selectors
- **Never** put business logic in models — use services
- All write operations that span multiple models must use `transaction.atomic()`
- Use `select_related` / `prefetch_related` in selectors to avoid N+1 queries
- Serializer `create()` / `update()` must delegate to service classes
- All custom exceptions must extend `rest_framework.exceptions.APIException`

### Naming Conventions

| Artifact | Convention | Example |
|---|---|---|
| Models | PascalCase singular | `SalesOrder` |
| Services | PascalCase + `Service` suffix | `SalesOrderService` |
| Selectors | PascalCase + `Selector` suffix | `SalesOrderSelector` |
| Serializers | PascalCase + `Serializer` suffix | `SalesOrderCreateSerializer` |
| Permissions | PascalCase, descriptive | `CanFulfilOrders` |
| Exceptions | PascalCase + `Error` suffix | `InsufficientStockError` |
| URL names | kebab-case | `order-list-create` |

### Commit Message Format

```
<type>(<scope>): <subject>

<body>
```

Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`

Example:
```
feat(sales): implement order fulfilment with inventory reduction

Adds SalesOrderService.fulfil_order() which atomically transitions
an order to FULFILLED and calls InventoryService.adjust_stock()
for each line item.
```

### Branch Strategy

| Branch | Purpose |
|---|---|
| `main` | Production-ready code only |
| `develop` | Integration branch |
| `feature/<name>` | New features |
| `fix/<name>` | Bug fixes |
| `hotfix/<name>` | Critical production fixes |
