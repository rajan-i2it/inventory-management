"""
User model admin configuration.

Extends Django's built-in UserAdmin for the custom email-based User model.
UserProfile is exposed as a stacked inline so both records can be managed
from a single page.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from accounts.models.user import User
from accounts.models.profile import UserProfile


class UserProfileInline(admin.StackedInline):
    """Inline editor for the UserProfile attached to a User."""

    model = UserProfile
    can_delete = False
    extra = 0
    readonly_fields = ["created_at", "updated_at"]
    fieldsets = (
        (None, {
            "fields": ("phone_number", "avatar", "address"),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Admin interface for the custom User model.

    Overrides BaseUserAdmin to replace username with email throughout,
    adds the role field, and embeds the UserProfile inline.
    """

    inlines = [UserProfileInline]

    # ------------------------------------------------------------------ list
    list_display = ["email", "first_name", "last_name", "role", "is_active", "is_staff", "date_joined"]
    list_filter = ["is_active", "is_staff", "role"]
    search_fields = ["email", "first_name", "last_name"]
    ordering = ["email"]

    # ----------------------------------------------------------- detail view
    readonly_fields = ["date_joined", "updated_at", "last_login"]

    fieldsets = (
        (None, {
            "fields": ("email", "password"),
        }),
        (_("Personal info"), {
            "fields": ("first_name", "last_name", "role"),
        }),
        (_("Permissions"), {
            "fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions"),
            "classes": ("collapse",),
        }),
        (_("Important dates"), {
            "fields": ("last_login", "date_joined", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    # ------------------------------------------------------------- add view
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "first_name", "last_name", "role", "password1", "password2"),
        }),
    )
