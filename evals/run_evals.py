#!/usr/bin/env python3
"""Eval gate for Ecosphere memory.

Runs the golden set against the real MemoryService on the local store with a
fake clock. It checks recall, selective forgetting, stale-memory rejection,
TTL expiry, and procedural reuse. The CI pipeline runs this on every push.

Run from the repo root:  python evals/run_evals.py
Exit code 0 = gate passed, 1 = gate failed.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "api"))

from app.evals import run_golden_set  # noqa: E402


def main() -> int:
    summary = run_golden_set(ROOT / "evals" / "golden-set.jsonl", ROOT / "evals" / "thresholds.json")
    print(f"Running {summary['total']} memory scenarios")
    for result in summary["results"]:
        if result["passed"]:
            print(f"  pass {result['id']} [{result['competency']}]")
        else:
            print(f"  FAIL {result['id']} [{result['competency']}]: {'; '.join(result['problems'])}")
    print(
        f"\nrecall_accuracy={summary['accuracy']:.2f} (min {summary['accuracy_min']}) "
        f"stale_violations={summary['stale_violations']} (max {summary['stale_violations_max']})"
    )
    ok = summary["gate"] == "pass"
    print("EVAL GATE: PASS" if ok else "EVAL GATE: FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
