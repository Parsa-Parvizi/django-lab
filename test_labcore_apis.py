import os
import sys
from pathlib import Path

import django
from django.test import Client, override_settings
from django.test.utils import CaptureQueriesContext
from django.db import connection


BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


def setup_django() -> None:
    """Initialize Django settings for standalone terminal execution."""
    # Update this module path if your settings live under a different package name.
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()


def run_endpoint_check(
    client: Client,
    name: str,
    url: str,
    max_queries: int | None = None,
    expected_status: int = 200,
) -> None:
    """Call an endpoint, measure SQL query count, and print a concise summary."""
    with CaptureQueriesContext(connection) as captured:
        response = client.get(url)

    query_count = len(captured)
    status_ok = response.status_code == expected_status
    budget_ok = True if max_queries is None else query_count <= max_queries

    mark = "PASS" if (status_ok and budget_ok) else "FAIL"
    budget_info = f" (budget <= {max_queries})" if max_queries is not None else ""
    print(f"[{mark}] {name}: status={response.status_code}, queries={query_count}{budget_info}")

    if not status_ok:
        print(f"       body={response.content.decode('utf-8', errors='replace')[:300]}")

    if max_queries is not None and not budget_ok:
        for idx, q in enumerate(captured, start=1):
            print(f"       Q{idx} ({q['time']}s): {q['sql']}")

def main() -> None:
    """Run standalone checks against labcore API endpoints."""
    setup_django()

    # Keep DEBUG=False or set ALLOWED_HOSTS for clean test client requests.
    with override_settings(ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"]):
        client = Client()

        print("=== Labcore API & Query Count Audit ===")
        run_endpoint_check(client, "Health Check", "/api/lab/health/", max_queries=3)
        run_endpoint_check(client, "Series List", "/api/lab/series/", max_queries=3)
        run_endpoint_check(
            client,
            "Episode List (filtered)",
            "/api/lab/episodes/?category=Backend&published=true&limit=10",
            max_queries=5,
        )
        run_endpoint_check(client, "Episode Detail (#1)", "/api/lab/episodes/1/", max_queries=3)
        run_endpoint_check(client, "Episodes Stats", "/api/lab/episodes/stats/", max_queries=4)

        # Verify 404 handling on a non-existent episode ID.
        run_endpoint_check(
            client,
            "Episode Detail (404)",
            "/api/lab/episodes/999999/",
            max_queries=3,
            expected_status=404,
        )


if __name__ == "__main__":
    main()