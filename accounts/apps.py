"""
Accounts application configuration.

Responsible for:
- User Management (create, update, deactivate users)
- Authentication (JWT login / logout / token refresh)
- Authorization (role-based access control)
- Roles and Permissions
"""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Accounts"

    def ready(self):
        # Import signal handlers when the app is ready
        import accounts.models.signals  # noqa: F401
