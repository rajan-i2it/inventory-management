"""
Category service.

All write operations for the Category model live here.
Views call this service; the service calls selectors for lookups.
"""

from django.utils.text import slugify

from products.models.category import Category
from products.selectors.category_selector import CategorySelector
from common.exceptions.base_exceptions import ValidationException

class CategoryService:
    """Business logic for category management."""

    @staticmethod
    def create_category(data: dict) -> Category:
        """
        Create a new category.

        If no slug is supplied in data it is auto-generated from the name.
        A numeric suffix (-2, -3 …) is appended when the generated slug
        already exists to guarantee uniqueness.

        Args:
            data: Validated data from CategorySerializer.

        Returns:
            The newly created Category instance.
        """
        if not data.get("slug"):
            data["slug"] = CategoryService._unique_slug(data["name"])

        return Category.objects.create(**data)

    @staticmethod
    def update_category(category_id: int, data: dict) -> Category:
        """
        Update an existing category.

        When the name is changed and no explicit slug is supplied, the slug
        is regenerated from the new name (with uniqueness suffix if needed).

        Args:
            category_id: PK of the category to update.
            data:        Validated partial data from CategorySerializer.

        Returns:
            The updated Category instance.

        Raises:
            CategoryNotFoundError: If no category with the given ID exists.
        """
        category = CategorySelector.get_category_by_id(category_id)
        
        if "name" in data and "slug" not in data:
            data["slug"] = CategoryService._unique_slug(
                data["name"], exclude_id=category_id
            )

        for field, value in data.items():
            setattr(category, field, value)
        
        category.save(update_fields=list(data.keys()) + ["updated_at"])
        return category

    @staticmethod
    def delete_category(category_id: int) -> None:
        """
        Hard-delete a category.

        Deletion is blocked when the category still has child categories or
        active products to prevent broken references.

        Args:
            category_id: PK of the category to delete.

        Raises:
            CategoryNotFoundError: If no category with the given ID exists.
            ValidationException:   If the category has children or active products.
        """
        category = CategorySelector.get_category_by_id(category_id)

        if category.children.exists():
            raise ValidationException(
                "Cannot delete a category that has child categories. "
                "Re-assign or delete the child categories first."
            )

        if category.products.filter(is_active=True).exists():
            raise ValidationException(
                "Cannot delete a category that has active products assigned to it. "
                "Archive or re-assign those products first."
            )

        category.delete()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _unique_slug(name: str, exclude_id: int = None) -> str:
        """
        Generate a unique slug from name.

        If the base slug already exists, append a numeric suffix (-2, -3 …)
        until a free slot is found.

        Args:
            name:       Source string for slug generation.
            exclude_id: PK of the category being updated; its own slug is
                        not treated as a collision.
        """
        base_slug = slugify(name)
        slug = base_slug
        counter = 2

        while True:
            qs = Category.objects.filter(slug=slug)
            if exclude_id is not None:
                qs = qs.exclude(pk=exclude_id)
            if not qs.exists():
                return slug
            slug = f"{base_slug}-{counter}"
            counter += 1
