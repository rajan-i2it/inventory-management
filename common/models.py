"""
Abstract base model providing audit timestamp fields.

All concrete models in this project should inherit from BaseModel
to ensure consistent created_at / updated_at tracking.
"""

from django.db import models


class BaseModel(models.Model):
    """
    Abstract base class that adds created_at and updated_at to every model.

    created_at  — set once when the record is first saved.
    updated_at  — updated automatically on every subsequent save.
    """

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
