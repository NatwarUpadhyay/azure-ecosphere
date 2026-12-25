#!/usr/bin/env python3
"""Small load test for the Ecosphere memory API.

Sends harness turns to a running API and reports latency percentiles and error
counts. Standard library only, so it runs anywhere Python 3.11+ runs.

Example (local API on port 8000):
    python scripts/load_test.py --url http://localhost:8000 --turns 200 --concurrency 10

Each virtual user alternates a write ("I prefer EUR currency.") and a recall
("Which currency should I use?") in its own user id, so memory ranking is
exercised under load. This is a smoke-level tool, not a full benchmark suite.
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

MESSAGES = (
    "I prefer EUR currency and short answers.",
    "Which currency should I use?",
)


def _turn(url: str, tenant: str, user: str, message: str, timeout: float) -> tuple[bool, float]:
    body = json.dumps({"message": message}).encode("utf-8")
    request = urllib.request.Request(
        f"{url.rstrip('/')}/v1/memory/turn",
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-Ecosphere-Tenant": tenant,
            "X-Ecosphere-User": user,
        },
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response.read()
            ok = 200 <= response.status < 300
    except (urllib.error.URLError, TimeoutError, OSError):
        ok = False
    return ok, time.perf_counter() - started


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--turns", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--tenant", default="contoso")
    parser.add_argument("--timeout", type=float, default=20.0)
    args = parser.parse_args()

    jobs = [
        (f"load_{index % args.concurrency}", MESSAGES[index % len(MESSAGES)])
        for index in range(args.turns)
    ]

    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        results = list(
            pool.map(
                lambda job: _turn(args.url, args.tenant, job[0], job[1], args.timeout),
                jobs,
            )
        )
    elapsed = time.perf_counter() - started

    latencies = sorted(latency for _, latency in results)
    errors = sum(1 for ok, _ in results if not ok)

    def percentile(fraction: float) -> float:
        if not latencies:
            return 0.0
        index = min(len(latencies) - 1, int(round(fraction * (len(latencies) - 1))))
        return latencies[index]

    report = {
        "url": args.url,
        "turns": args.turns,
        "concurrency": args.concurrency,
        "errors": errors,
        "elapsed_seconds": round(elapsed, 3),
        "turns_per_second": round(len(results) / elapsed, 2) if elapsed else 0.0,
        "latency_ms": {
            "p50": round(percentile(0.50) * 1000, 1),
            "p95": round(percentile(0.95) * 1000, 1),
            "p99": round(percentile(0.99) * 1000, 1),
            "mean": round((statistics.mean(latencies) if latencies else 0.0) * 1000, 1),
        },
    }
    print(json.dumps(report, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
