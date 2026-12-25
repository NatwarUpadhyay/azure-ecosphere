"""Golden-set eval runner. Used by evals/run_evals.py and the console.

Runs every scenario against a fresh MemoryService on the local store with a
fake clock. Each scenario starts clean, so order does not matter.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .models import MemoryType
from .service import MemoryService
from .store import InMemoryStore

TENANT = "eval-tenant"
USER = "eval-user"


class FakeClock:
    def __init__(self) -> None:
        self.value = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.value

    def advance(self, days: float) -> None:
        self.value += timedelta(days=days)


def run_scenario(scenario: dict[str, Any]) -> list[str]:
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


def run_golden_set(golden_path: Path, thresholds_path: Path) -> dict[str, Any]:
    """Run all scenarios and return a JSON-ready result dict."""
    thresholds = json.loads(thresholds_path.read_text())
    scenarios = [
        json.loads(line)
        for line in golden_path.read_text().splitlines()
        if line.strip()
    ]

    results = []
    stale_violations = 0
    for scenario in scenarios:
        try:
            problems = run_scenario(scenario)
        except Exception as exc:  # noqa: BLE001 - keep the gate running
            problems = [f"error: {exc}"]
        if problems:
            if any("stale text" in problem for problem in problems):
                stale_violations += 1
        results.append(
            {
                "id": scenario["id"],
                "competency": scenario.get("competency", "?"),
                "passed": not problems,
                "problems": problems,
            }
        )

    passed = sum(1 for r in results if r["passed"])
    accuracy = passed / max(1, len(scenarios))
    accuracy_min = float(thresholds["recall_accuracy_min"])
    stale_max = int(thresholds["stale_violations_max"])
    gate = "pass" if accuracy >= accuracy_min and stale_violations <= stale_max else "fail"

    return {
        "total": len(scenarios),
        "passed": passed,
        "failed": len(scenarios) - passed,
        "accuracy": round(accuracy, 4),
        "accuracy_min": accuracy_min,
        "stale_violations": stale_violations,
        "stale_violations_max": stale_max,
        "gate": gate,
        "results": results,
    }
