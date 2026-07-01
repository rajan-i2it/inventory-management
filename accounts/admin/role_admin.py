"""
Role model admin configuration.
"""

from django.contrib import admin
from accounts.models.role import Role


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    """Admin interface for the Role model."""

    list_display = ["name", "description", "created_at", "updated_at"]
    search_fields = ["name"]
    ordering = ["name"]
    readonly_fields = ["created_at", "updated_at"]

    fieldsets = (
        (None, {
            "fields": ("name", "description"),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )
