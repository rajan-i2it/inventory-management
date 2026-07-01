"""
Standard pagination classes.

Configured as the default in REST_FRAMEWORK["DEFAULT_PAGINATION_CLASS"].
"""

from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class StandardResultsSetPagination(PageNumberPagination):
    """
    Default pagination for all list endpoints.

    Returns pages of 20 items by default.
    Clients can override with ?page_size=N (max 100).

    Response envelope:
    {
        "count": 150,
        "next": "http://...",
        "previous": "http://...",
        "page_size": 20,
        "results": [ ... ]
    }
    """

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
    page_query_param = "page"

    def get_paginated_response(self, data):
        return Response(
            {
                "count": self.page.paginator.count,
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
                "page_size": self.get_page_size(self.request),
                "results": data,
            }
        )

    def get_paginated_response_schema(self, schema):
        return {
            "type": "object",
            "properties": {
                "count": {"type": "integer"},
                "next": {"type": "string", "nullable": True},
                "previous": {"type": "string", "nullable": True},
                "page_size": {"type": "integer"},
                "results": schema,
            },
        }
