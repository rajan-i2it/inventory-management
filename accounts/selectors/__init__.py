"""
Accounts selectors package.

Selectors are read-only query functions that retrieve data from the database.
They encapsulate all ORM queries for the accounts domain, keeping views and
services free of direct database access.
"""

from accounts.selectors.user_selector import UserSelector
from accounts.selectors.role_selector import RoleSelector

__all__ = ["UserSelector", "RoleSelector"]
