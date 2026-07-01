"""
Audit middleware.

Records who made write requests (POST/PUT/PATCH/DELETE) for compliance and auditing.
Writes to the dedicated audit.log handler defined in settings.
"""

import logging

audit_logger = logging.getLogger("audit")

AUDIT_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class AuditMiddleware:
    """
    Middleware that logs mutating requests to the audit log.

    TODO:
    - Capture user ID, action (method + path), timestamp, IP address
    - Log after response so status code can be included
    - Skip unauthenticated requests if required
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if request.method in AUDIT_METHODS:
            # TODO: Write audit entry
            pass

        return response
