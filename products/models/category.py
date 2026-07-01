"""
Category model.

Supports hierarchical (tree) product categories using a self-referential FK.
"""

from django.db import models
from django.utils.text import slugify

from common.models import BaseModel


class Category(BaseModel):
    """
    Product category with optional parent for hierarchy.

    slug is auto-generated from name on first save and never changed
    automatically thereafter — callers that rename a category must
    explicitly pass a new slug or let the service regenerate it.
    """

    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, max_length=120)
    description = models.TextField(blank=True, default="")
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "products_category"
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
