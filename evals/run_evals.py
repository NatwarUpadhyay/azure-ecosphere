#!/usr/bin/env python3
"""Eval gate for Ecosphere memory.

Runs the golden set against the real MemoryService on the local store with a
fake clock. It checks recall, selective forgetting, stale-memory rejection,
TTL expiry, and procedural reuse. The CI pipeline runs this on every push.

Run from the repo root:  python evals/run_evals.py
Exit code 0 = gate passed, 1 = gate failed.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "api"))

from app.models import MemoryType  # noqa: E402
from app.service import MemoryService  # noqa: E402
from app.store import InMemoryStore  # noqa: E402

TENANT = "eval-tenant"
USER = "eval-user"


class FakeClock:
    def __init__(self) -> None:
        self.value = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.value

    def advance(self, days: float) -> None:
        self.value += timedelta(days=days)


def run_scenario(scenario: dict) -> list[str]:
    clock = FakeClock()
    service = MemoryService(InMemoryStore(), clock=clock)
    hits = []

    for step in scenario["steps"]:
        action = step["action"]
        if action == "remember":
            service.remember(
                tenant_id=TENANT,
                user_id=USER,
                type=MemoryType(step["type"]),
                key=step.get("key"),
                content=step["content"],
                ttl_days=step.get("ttl_days"),
            )
        elif action == "recall":
            hits = service.recall(
                tenant_id=TENANT,
                user_id=USER,
                query=step.get("query", ""),
                limit=10,
            )
        elif action == "forget":
            service.forget(
                tenant_id=TENANT,
                user_id=USER,
                key=step.get("key"),
                ids=step.get("ids"),
                everything=step.get("everything", False),
            )
        elif action == "advance":
            clock.advance(step["days"])
        elif action == "sweep":
            service.sweep_expired(tenant_id=TENANT)
        else:
            raise ValueError(f"unknown step action: {action}")

    keys = {hit.item.key for hit in hits if hit.item.key}
    contents = " \n ".join(hit.item.content.lower() for hit in hits)
    expect = scenario.get("expect", {})
    problems: list[str] = []

    for key in expect.get("include_keys", []):
        if key not in keys:
            problems.append(f"missing key '{key}'")
    for key in expect.get("exclude_keys", []):
        if key in keys:
            problems.append(f"unexpected key '{key}'")
    for text in expect.get("must_contain", []):
        if text.lower() not in contents:
            problems.append(f"missing text '{text}'")
    for text in expect.get("must_not_contain", []):
        if text.lower() in contents:
            problems.append(f"stale text '{text}'")
    if expect.get("recall_empty") and hits:
        problems.append("expected an empty recall")
    return problems


def main() -> int:
    golden_path = ROOT / "evals" / "golden-set.jsonl"
    thresholds = json.loads((ROOT / "evals" / "thresholds.json").read_text())
    scenarios = [
        json.loads(line)
        for line in golden_path.read_text().splitlines()
        if line.strip()
    ]

    passed = 0
    stale_violations = 0
    print(f"Running {len(scenarios)} memory scenarios")

    for scenario in scenarios:
        try:
            problems = run_scenario(scenario)
        except Exception as exc:  # noqa: BLE001 - keep the gate running
            problems = [f"error: {exc}"]
        competency = scenario.get("competency", "?")
        if problems:
            print(f"  FAIL {scenario['id']} [{competency}]: {'; '.join(problems)}")
            if any("stale text" in problem for problem in problems):
                stale_violations += 1
        else:
            passed += 1
            print(f"  pass {scenario['id']} [{competency}]")

    accuracy = passed / max(1, len(scenarios))
    accuracy_min = float(thresholds["recall_accuracy_min"])
    stale_max = int(thresholds["stale_violations_max"])
    print(
        f"\nrecall_accuracy={accuracy:.2f} (min {accuracy_min}) "
        f"stale_violations={stale_violations} (max {stale_max})"
    )

    ok = accuracy >= accuracy_min and stale_violations <= stale_max
    print("EVAL GATE: PASS" if ok else "EVAL GATE: FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
