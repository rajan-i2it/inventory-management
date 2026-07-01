"""
Role model.

Represents a user role (e.g. Admin, Manager, Staff) used
for role-based access control across the system.
"""

from django.db import models
from common.models import BaseModel


class Role(BaseModel):
    """
    User role definition.

    Roles are named constants (e.g. "Admin", "Manager", "Staff") that are
    assigned to users. Permission checks compare against role.name.
    """

    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = "accounts_role"
        verbose_name = "Role"
        verbose_name_plural = "Roles"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
