"""
Request logging middleware.

Logs incoming HTTP requests and outgoing responses for observability.
"""

import logging
import time

logger = logging.getLogger("django.request")


class RequestLoggingMiddleware:
    """
    Middleware that logs request method, path, status code, and response time.

    TODO:
    - Log request method, path, query params (sanitised)
    - Log response status code and elapsed time in milliseconds
    - Exclude health check endpoints
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.monotonic()

        # TODO: Log incoming request

        response = self.get_response(request)

        # TODO: Log outgoing response with elapsed_ms

        return response
