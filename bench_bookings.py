import os
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

# Add project root to sys.path so Django settings resolve cleanly
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.db import connection, reset_queries  # noqa: E402
from django.test import Client  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402


def benchmark_endpoint(
    url: str,
    label: str,
    runs: int = 20,
    warmup: int = 2,
    headers: dict[str, str] | None = None,
) -> dict[str, float | int]:
    # Enable DEBUG temporarily only inside this script if SQL timings are needed
    previous_debug = settings.DEBUG
    settings.DEBUG = True

    # Allow Django's test client host during local benchmarking
    if "testserver" not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS = [*settings.ALLOWED_HOSTS, "testserver"]
        
    client = Client()
    request_headers = headers or {}

    try:
        # Warm up caches and connection pool before measuring
        for _ in range(warmup):
            resp = client.get(url, **request_headers)
            if resp.status_code != 200:
                raise RuntimeError(f"Warm-up failed for {url}: HTTP {resp.status_code}")

        response_times_ms: list[float] = []
        sql_times_ms: list[float] = []
        query_counts: list[int] = []
        duplicate_counts: list[int] = []

        for _ in range(runs):
            reset_queries()
            with CaptureQueriesContext(connection) as captured:
                t0 = time.perf_counter()
                response = client.get(url, **request_headers)
                elapsed_ms = (time.perf_counter() - t0) * 1000.0

            if response.status_code != 200:
                raise RuntimeError(f"Benchmark failed for {url}: HTTP {response.status_code}")

            sql_statements = [q.get("sql", "") for q in captured]
            sql_counts = Counter(sql_statements)
            duplicates = sum(count - 1 for count in sql_counts.values() if count > 1)

            sql_ms = sum(float(q.get("time", 0.0)) for q in captured) * 1000.0

            response_times_ms.append(elapsed_ms)
            sql_times_ms.append(sql_ms)
            query_counts.append(len(captured))
            duplicate_counts.append(duplicates)

        return {
            "label": label,
            "url": url,
            "queries": statistics.median(query_counts),
            "duplicates": statistics.median(duplicate_counts),
            "sql_median_ms": statistics.median(sql_times_ms),
            "resp_median_ms": statistics.median(response_times_ms),
        }
    finally:
        settings.DEBUG = previous_debug


def print_result(result: dict[str, float | int]) -> None:
    print(f"\n=== {result['label']} ({result['url']}) ===")
    print(f"Total SQL Queries (median) : {result['queries']:.0f}")
    print(f"Duplicate Queries (median) : {result['duplicates']:.0f}")
    print(f"SQL Execution Time (median): {result['sql_median_ms']:.2f} ms")
    print(f"Response Time (median)     : {result['resp_median_ms']:.2f} ms")


def main() -> None:
    # Leading slash is required for Django test Client paths
    before_url = os.getenv("BENCH_BEFORE_URL", "/api/bookings/result/")
    after_url = os.getenv("BENCH_AFTER_URL", "/api/bookings/result/")
    runs = int(os.getenv("BENCH_RUNS", "20"))

    headers: dict[str, str] = {}
    auth_header = os.getenv("BENCH_AUTH_HEADER")
    if auth_header:
        headers["HTTP_AUTHORIZATION"] = auth_header

    before_res = benchmark_endpoint(before_url, "BEFORE (N+1)", runs=runs, headers=headers)
    after_res = benchmark_endpoint(after_url, "AFTER (Optimized)", runs=runs, headers=headers)

    print_result(before_res)
    print_result(after_res)


if __name__ == "__main__":
    main()