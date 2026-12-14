import time
import tracemalloc
from dataclasses import dataclass
from typing import Callable, TypeVar

from django.db import connection
from django.test.utils import CaptureQueriesContext

T = TypeVar("T")


@dataclass
class BenchmarkResult:
    """Store query count, wall time, and peak memory for a single run."""

    label: str
    queries: int
    elapsed_ms: float
    peak_memory_kb: float
    total_sql_ms: float


def measure_block(label: str, fn: Callable[[], T]) -> tuple[T, BenchmarkResult]:
    """Run a callable while measuring SQL queries, elapsed time, and peak memory."""
    tracemalloc.start()
    start_time = time.perf_counter()

    with CaptureQueriesContext(connection) as captured:
        result = fn()

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    total_sql_ms = sum(float(q.get("time", 0.0)) * 1000.0 for q in captured)
    metrics = BenchmarkResult(
        label=label,
        queries=len(captured),
        elapsed_ms=round(elapsed_ms, 2),
        peak_memory_kb=round(peak_bytes / 1024.0, 2),
        total_sql_ms=round(total_sql_ms, 2),
    )
    return result, metrics


def print_comparison(baseline: BenchmarkResult, optimized: BenchmarkResult) -> None:
    """Print a side-by-side comparison table for terminal demos."""
    q_diff = optimized.queries - baseline.queries
    t_diff = round(optimized.elapsed_ms - baseline.elapsed_ms, 2)
    m_diff = round(optimized.peak_memory_kb - baseline.peak_memory_kb, 2)

    print("\n" + "=" * 78)
    print(f"Benchmark Comparison: {baseline.label}  -->  {optimized.label}")
    print("=" * 78)
    print(f"{'Metric':<20} | {'Baseline':<15} | {'Optimized':<15} | {'Delta':<18}")
    print("-" * 78)
    print(f"{'SQL Queries':<20} | {baseline.queries:<15} | {optimized.queries:<15} | {q_diff:+d}")
    print(f"{'Elapsed (ms)':<20} | {baseline.elapsed_ms:<15} | {optimized.elapsed_ms:<15} | {t_diff:+.2f} ms")
    print(f"{'SQL Time (ms)':<20} | {baseline.total_sql_ms:<15} | {optimized.total_sql_ms:<15} | -")
    print(
        f"{'Peak Mem (KB)':<20} | {baseline.peak_memory_kb:<15} | "
        f"{optimized.peak_memory_kb:<15} | {m_diff:+.2f} KB"
    )
    print("=" * 78)