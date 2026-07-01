"""
Category model admin configuration.
"""

from django.contrib import admin

from products.models.category import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """
    Admin interface for the Category model.

    prepopulated_fields auto-fills slug from name while typing in the add/change
    form so admins rarely need to touch the slug directly.
    """

    # ------------------------------------------------------------------ list
    list_display = ["name", "slug", "parent", "is_active", "created_at"]
    list_filter = ["is_active"]
    search_fields = ["name", "slug"]
    ordering = ["name"]

    # ----------------------------------------------------------- detail view
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ["created_at", "updated_at"]

    fieldsets = (
        (None, {
            "fields": ("name", "slug", "description"),
        }),
        ("Hierarchy", {
            "fields": ("parent", "is_active"),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )
