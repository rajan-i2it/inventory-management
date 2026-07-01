"""
UserProfile model.

One-to-one extension of User for optional profile data.
Created automatically via a post_save signal on User.
"""

from django.conf import settings
from django.db import models
from common.models import BaseModel
from common.validators.common_validators import validate_phone_number


class UserProfile(BaseModel):
    """
    Optional profile data attached to a User.

    Kept separate from User to avoid bloating the auth table with
    nullable columns that most queries never need.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        default="",
        validators=[validate_phone_number],
    )
    avatar = models.ImageField(
        upload_to="avatars/",
        blank=True,
        null=True,
    )
    address = models.TextField(blank=True, default="")

    class Meta:
        db_table = "accounts_user_profile"
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self) -> str:
        return f"Profile({self.user.email})"
