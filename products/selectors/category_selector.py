"""
Category selectors.

Read-only ORM queries for the Category model.
No business logic lives here — only data retrieval.
"""

from django.db.models import QuerySet

from products.models.category import Category
from products.exceptions.category_exceptions import CategoryNotFoundError


class CategorySelector:
    """Read-only query helpers for Category retrieval."""

    @staticmethod
    def get_category_by_id(category_id: int) -> Category:
        """
        Return a Category by primary key with its parent pre-fetched.

        Raises:
            CategoryNotFoundError: If no category with the given ID exists.
        """
        try:
            return Category.objects.select_related("parent").get(pk=category_id)
        except Category.DoesNotExist:
            raise CategoryNotFoundError()

    @staticmethod
    def get_all_categories() -> QuerySet:
        """
        Return all active categories with their parent pre-fetched, ordered by name.

        The view layer may apply additional filtering (e.g. parent=None for
        root-only) on top of this base QuerySet.
        """
        return (
            Category.objects
            .select_related("parent")
            .filter(is_active=True)
            .order_by("name")
        )
