"""Planner eval gate: 12 plain-English requirements must map to the expected plan.

Run from the repo root:  python evals/run_planner_evals.py
Exit code 0 means every scenario passed. Any mismatch fails the gate.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "api"))

from app.planner import PlanRequestError, build_plan  # noqa: E402


def check(case: dict) -> list[str]:
    expect = case.get("expect", {})
    problems: list[str] = []
    try:
        plan = build_plan(case["request"])
    except PlanRequestError:
        return [] if expect.get("refuse") else ["expected a plan, got a refusal"]
    if expect.get("refuse"):
        return ["expected a refusal, got a plan"]

    chosen = " ".join([plan["decisions"][0]["choice"], plan["decisions"][0]["sku"]])
    for needle in expect.get("compute_contains", []):
        if needle not in chosen:
            problems.append(f"compute: expected {needle!r} in {chosen!r}")
    for key, value in expect.get("params", {}).items():
        actual = plan["bicep_params"].get(key)
        if actual != value:
            problems.append(f"param {key}: expected {value!r}, got {actual!r}")
    for key, value in expect.get("signals", {}).items():
        actual = plan["signals"].get(key)
        if actual != value:
            problems.append(f"signal {key}: expected {value!r}, got {actual!r}")
    minimum = expect.get("questions_min")
    if minimum is not None and len(plan["questions"]) < minimum:
        problems.append(f"questions: expected at least {minimum}, got {len(plan['questions'])}")
    return problems


def main() -> int:
    golden = ROOT / "evals" / "planner-golden-set.jsonl"
    cases = [json.loads(line) for line in golden.read_text(encoding="utf-8").splitlines() if line.strip()]
    failed = 0
    for case in cases:
        problems = check(case)
        status = "PASS" if not problems else "FAIL"
        print(f"[{status}] {case['id']}")
        for problem in problems:
            print(f"    {problem}")
        if problems:
            failed += 1
    passed = len(cases) - failed
    print(f"PLANNER EVAL: {passed}/{len(cases)} passed")
    print("PLANNER GATE:", "PASS" if failed == 0 else "FAIL")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
