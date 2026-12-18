from django.conf import settings
from django.db import connection


class QueryCountHeaderMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not settings.DEBUG:
            return self.get_response(request)

        start_count = len(connection.queries)
        response = self.get_response(request)
        response["X-DB-Query-Count"] = str(len(connection.queries) - start_count)
        return response