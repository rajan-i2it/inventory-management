"""
Logger factory functions.

Usage:
    from common.logging import get_app_logger, get_audit_logger

    logger = get_app_logger(__name__)
    logger.info("User created", extra={"user_id": 42})

    audit = get_audit_logger()
    audit.info("User login", extra={"user_id": 42, "ip": "127.0.0.1"})
"""

import logging


def get_app_logger(name: str) -> logging.Logger:
    """
    Return the application logger for the given module name.

    Args:
        name: Typically __name__ of the calling module.
    """
    return logging.getLogger(name)


def get_audit_logger() -> logging.Logger:
    """
    Return the dedicated audit logger.

    Writes to audit.log defined in LOGGING settings.
    Use for recording user actions for compliance purposes.
    """
    return logging.getLogger("audit")
