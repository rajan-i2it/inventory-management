"""
Date and time utility functions.
"""

from datetime import datetime
import pytz


def now_utc() -> datetime:
    """Return the current UTC datetime as a timezone-aware object."""
    return datetime.now(tz=pytz.utc)


def format_datetime(dt: datetime, fmt: str = "%Y-%m-%dT%H:%M:%SZ") -> str:
    """
    Format a datetime object to an ISO 8601 string.

    TODO: Handle None gracefully.
    """
    if dt is None:
        return None
    return dt.strftime(fmt)
