"""Latency / throughput / RAM benchmark for a single-packet step (plan 6.2: Raspberry Pi, one core).

`benchmark_callable(fn, n)` times `fn()` n times after a warm-up and reports ms per call, calls per
second and peak RSS. Works for a torch step and for an onnxruntime session (wrap it in a lambda).
"""

from __future__ import annotations

import os
import statistics
import time
from collections.abc import Callable


def peak_rss_mb() -> float | None:
    try:
        import psutil

        return psutil.Process(os.getpid()).memory_info().rss / 1e6
    except ImportError:
        try:
            import resource

            return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        except ImportError:
            return None


def benchmark_callable(fn: Callable[[], object], n: int = 1000, warmup: int = 50) -> dict[str, float | None]:
    for _ in range(warmup):
        fn()
    times = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1e3)
    return {"ms_per_call_median": statistics.median(times), "ms_per_call_p95": sorted(times)[int(0.95 * n) - 1],
            "calls_per_s": 1e3 / statistics.mean(times), "n": n, "peak_rss_mb": peak_rss_mb()}
