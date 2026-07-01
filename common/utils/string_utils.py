"""
String utility functions.
"""


def generate_unique_code(prefix: str, length: int = 8) -> str:
    """
    Generate a unique alphanumeric code with a given prefix.

    Example: generate_unique_code("ORD") → "ORD-A3F9K2"

    TODO: Implement using uuid or random.choices.
    """
    raise NotImplementedError


def slugify_unique(text: str, model_class, field_name: str = "slug") -> str:
    """
    Generate a unique slug for the given model class.

    Appends a numeric suffix if the slug already exists.

    TODO: Implement.
    """
    raise NotImplementedError
