"""Multi-agent orchestration: a bounded, deterministic agent team for one request.

Six agents cooperate on one user message, and each hop leaves a handoff record
in the response trace:

1. policy      - guardrail: secret-like content is refused before any worker runs
2. router      - classifies the request: memory turn, deployment plan, or blocked
3. memory      - runs the harness turn: extract, remember, recall, forget, answer
4. context     - builds the budgeted context packet (read-only)
5. planner     - only for deployment requests: plain English to a Bicep plan
6. synthesizer - joins worker output into one answer with the trace

Safety rules (see docs/adr/0010-multi-agent-orchestrator.md):
- No agent deploys anything. The planner agent proposes; a second human approves.
- Hops are bounded (TEAM_MAX_HOPS); the run stops when the budget is reached.
- No model is needed. Every agent is a pure function of the request, the
  memory service, and the optional knowledge client.
- The whole run is one audit event (`agents.run`) in the hash chain.
"""

from __future__ import annotations

import time
import uuid
from typing import Any

from .answer import AnswerModel
from .harness import run_turn
from .knowledge import KnowledgeClient
from .planner import PlanRequestError
from .service import (
    InvalidMemoryRequest,
    MemoryService,
    SensitiveContentError,
    looks_sensitive,
)

ORCHESTRATOR_VERSION = "1"
TEAM_MAX_HOPS = 5

TEAM: list[dict[str, Any]] = [
    {
        "id": "policy",
        "name": "Policy agent",
        "role": "Guardrail check before any work",
        "tools": ["secret_guard", "injection_guard"],
        "hands_off_to": ["router"],
    },
    {
        "id": "router",
        "name": "Router agent",
        "role": "Classifies the request and picks the workers",
        "tools": ["intent_router"],
        "hands_off_to": ["memory", "context", "planner"],
    },
    {
        "id": "memory",
        "name": "Memory agent",
        "role": "Extracts, stores, supersedes, recalls, and forgets memory",
        "tools": ["remember", "recall", "forget"],
        "hands_off_to": ["context", "planner", "synthesizer"],
    },
    {
        "id": "context",
        "name": "Context agent",
        "role": "Builds the token-budgeted context packet (read-only)",
        "tools": ["context_packet"],
        "hands_off_to": ["planner", "synthesizer"],
    },
    {
        "id": "planner",
        "name": "Planner agent",
        "role": "Turns a deployment requirement into a plan. Never deploys",
        "tools": ["build_plan"],
        "hands_off_to": ["synthesizer"],
    },
    {
        "id": "synthesizer",
        "name": "Synthesizer agent",
        "role": "Joins worker output into one answer with the trace",
        "tools": ["compose_answer"],
        "hands_off_to": [],
    },
]

_PLAN_SIGNALS = (
    "deploy",
    "deployment",
    "host",
    "hosting",
    "provision",
    "infrastructure",
    "bicep",
    "container app",
    "cosmos",
    "azure",
    "kubernetes",
    "workload",
    "environment",
    "multi-region",
    "multi region",
    "failover",
    "gpu",
    "fine-tune",
    "fine tune",
    "data residency",
    "private network",
    "architecture",
)


def _looks_like_plan(text: str) -> bool:
    """Heuristic router: does this message ask for a deployment plan?"""
    lower = text.lower()
    if any(signal in lower for signal in _PLAN_SIGNALS):
        return True
    # "a chat assistant for 800 users in the EU" style requests.
    has_audience = "users" in lower or "employees" in lower or "staff" in lower
    has_place_or_kind = any(word in lower for word in (" in ", "region", "assistant", "chatbot", "copilot"))
    return has_audience and has_place_or_kind


def team_roster() -> dict[str, Any]:
    """Return the agent roster, protocol version, and hop limit."""
    return {
        "orchestrator_version": ORCHESTRATOR_VERSION,
        "team": TEAM,
        "max_hops": TEAM_MAX_HOPS,
        "protocol": (
            "Sequential handoff: each agent reads the previous handoff summary, "
            "does one job, and passes a short packet. Every hop is in the trace."
        ),
        "safety": [
            "No agent deploys. The planner proposes and a second user approves.",
            "Secret-like content stops at the policy agent.",
            "The run is one audit event (agents.run) in the SHA-256 hash chain.",
        ],
    }


def run_team(
    service: MemoryService,
    *,
    tenant_id: str,
    user_id: str,
    message: str,
    model: AnswerModel | None = None,
    knowledge: KnowledgeClient | None = None,
    budget_tokens: int | None = None,
) -> dict[str, Any]:
    """Run the agent team on one message and return answer, trace, and handoffs."""
    text = (message or "").strip()
    if not text:
        raise InvalidMemoryRequest("message must not be empty")

    run_id = "run_" + uuid.uuid4().hex[:12]
    started = time.perf_counter()
    steps: list[dict[str, Any]] = []
    handoffs: list[dict[str, Any]] = []
    names = {agent["id"]: agent["name"] for agent in TEAM}

    def hop(agent_id: str, status: str, detail: str, to: str | None = None, packet: str | None = None) -> None:
        """Record one agent step. A handoff is recorded when `to` is set."""
        step = {
            "agent": agent_id,
            "name": names[agent_id],
            "status": status,
            "detail": detail,
            "handoff_to": to,
            "handoff_summary": packet,
            "ms": 0,
        }
        steps.append(step)
        if to is not None:
            handoffs.append(
                {
                    "from": agent_id,
                    "from_name": names[agent_id],
                    "to": to,
                    "to_name": names[to],
                    "summary": packet or "",
                }
            )
        step["ms"] = int((time.perf_counter() - started) * 1000)

    hops_left = lambda: TEAM_MAX_HOPS - len(handoffs)  # noqa: E731

    # 1. Policy agent: guardrail first.
    blocked = looks_sensitive(text)
    if blocked:
        hop(
            "policy",
            "blocked",
            "Secret-like content found. The memory, context, and planner agents are skipped.",
            "router",
            "blocked: secret guard",
        )
    else:
        hop("policy", "ok", "No secret-like content. Request may continue.", "router", "pass: secret guard")

    # 2. Router agent: classify the request.
    if blocked:
        route = "blocked"
    elif _looks_like_plan(text):
        route = "plan"
    else:
        route = "memory"
    route_detail = {
        "memory": "Memory turn: extract, remember, recall, or forget.",
        "plan": "Deployment request: the planner agent is needed.",
        "blocked": "Blocked by policy: refusal only, no workers.",
    }[route]
    hop("router", "ok", f"Route: {route}. {route_detail}", "memory", f"route={route}")

    # 3. Memory agent: the harness turn always runs (it also produces the refusal).
    turn = run_turn(
        service,
        tenant_id=tenant_id,
        user_id=user_id,
        message=text,
        model=model,
        knowledge=knowledge,
    )
    if turn["rejected"]:
        memory_status = "blocked"
        memory_detail = "Secret-like content refused and audited. Nothing stored."
    elif turn["limited"]:
        memory_status = "warn"
        memory_detail = (
            f"Remembered {len(turn['remembered'])}, recalled {len(turn['recalled'])}, "
            f"forgot {turn['forgotten']}; item limit reached for some writes."
        )
    else:
        memory_status = "ok"
        memory_detail = (
            f"Remembered {len(turn['remembered'])}, recalled {len(turn['recalled'])}, "
            f"forgot {turn['forgotten']}."
        )
    hop("memory", memory_status, memory_detail, "context", "memory turn complete" if not blocked else "refusal issued")

    # 4. Context agent: budgeted packet, read-only.
    packet: dict[str, Any] | None = None
    if blocked:
        hop("context", "skip", "Skipped: the message was refused by the policy agent.", None, None)
    else:
        try:
            packet = service.preview_context(
                tenant_id=tenant_id,
                user_id=user_id,
                message=text,
                knowledge=knowledge,
                budget_tokens=budget_tokens,
            )
        except (SensitiveContentError, InvalidMemoryRequest) as exc:
            hop("context", "warn", f"No context packet: {exc}", "planner" if route == "plan" else None, None)
        else:
            budget = packet["token_budget"]
            counts = packet["counts"]
            hop(
                "context",
                "ok",
                (
                    f"Packet {packet['context_hash'][:12]}…: {budget['used_tokens']}/{budget['limit_tokens']} "
                    f"tokens, memory {counts['memory_included']}/{counts['memory_candidates']} included, "
                    f"{counts['memory_dropped']} dropped."
                ),
                "planner" if route == "plan" else "synthesizer",
                f"context_hash={packet['context_hash'][:12]}",
            )

    # 5. Planner agent: only for deployment requests, and only when hops remain.
    plan: dict[str, Any] | None = None
    if route != "plan":
        hop("planner", "skip", "Not a deployment request. The planner agent was not called.", None, None)
    elif hops_left() <= 0:
        hop("planner", "skip", "Hop budget reached. Ask again with a shorter request.", None, None)
    else:
        try:
            plan = service.plan_cloud(tenant_id=tenant_id, user_id=user_id, request=text)
        except (SensitiveContentError, PlanRequestError) as exc:
            hop("planner", "blocked", str(exc), "synthesizer", "blocked: unsafe or invalid requirement")
        else:
            blockers = len(plan.get("questions") or [])
            hop(
                "planner",
                "ok",
                (
                    f"Plan {plan['id']} · hash {plan['plan_hash'][:12]}… · {len(plan['decisions'])} decisions · "
                    f"{len(plan['cost_drivers'])} cost drivers · {blockers} open question(s). Status: proposed."
                ),
                "synthesizer",
                f"plan_hash={plan['plan_hash'][:12]}",
            )

    # 6. Synthesizer agent: one answer from the workers.
    if blocked:
        answer = turn["answer"]
        synth_detail = "Returned the refusal from the memory agent. No workers used the content."
    elif plan is not None:
        lines = [
            f"Plan {plan['id']} is ready for review: {plan['summary']}",
            "Status: proposed. A different user must approve this plan, and no deployment runs from Ecosphere.",
            f"Plan hash: {plan['plan_hash']}",
        ]
        if turn["remembered"]:
            lines.append(f"Memory agent: saved {len(turn['remembered'])} item(s) from this message.")
        if turn["recalled"]:
            lines.append(f"Memory agent: recalled {len(turn['recalled'])} memory item(s) for context.")
        if packet is not None:
            budget = packet["token_budget"]
            lines.append(
                f"Context agent: {budget['used_tokens']}/{budget['limit_tokens']} tokens used "
                f"({packet['counts']['memory_included']} memory item(s) included, "
                f"{packet['counts']['memory_dropped']} dropped)."
            )
        answer = "\n".join(lines)
        synth_detail = "Joined the planner output, memory changes, and context budget into one answer."
    elif route == "plan" and any(s["agent"] == "planner" and s["status"] == "blocked" for s in steps):
        answer = (
            "The planner agent did not build a plan: " + (steps[-1]["detail"] if steps else "unsafe requirement") +
            " No deployment runs from Ecosphere."
        )
        synth_detail = "Returned the planner refusal."
    else:
        answer = turn["answer"]
        if packet is not None:
            budget = packet["token_budget"]
            answer += (
                f"\n\nContext packet: {budget['used_tokens']}/{budget['limit_tokens']} tokens, "
                f"{packet['counts']['memory_included']} memory item(s) included, "
                f"{packet['counts']['memory_dropped']} dropped (hash {packet['context_hash'][:12]}…)."
            )
        synth_detail = "Returned the memory answer with the context budget summary."

    hop("synthesizer", "ok", synth_detail, None, None)

    # One audit event for the whole run, then verify the chain.
    service.audit.record(
        "agents.run",
        tenant_id=tenant_id,
        user_id=user_id,
        run_id=run_id,
        route=route,
        hops=len(handoffs),
        agents=[f"{s['agent']}:{s['status']}" for s in steps],
        plan_hash=plan["plan_hash"] if plan is not None else None,
        context_hash=packet["context_hash"] if packet is not None else None,
    )
    service.telemetry.count("agent_runs", tenant_id=tenant_id, user_id=user_id)
    if handoffs:
        service.telemetry.count("agent_handoffs", tenant_id=tenant_id, user_id=user_id, n=len(handoffs))
    chain = service.audit.verify(tenant_id=tenant_id, user_id=user_id)

    return {
        "run_id": run_id,
        "orchestrator_version": ORCHESTRATOR_VERSION,
        "message": text,
        "route": route,
        "answer": answer,
        "agents": steps,
        "handoffs": handoffs,
        "hops": len(handoffs),
        "max_hops": TEAM_MAX_HOPS,
        "plan": plan,
        "context": {
            "context_hash": packet["context_hash"],
            "token_budget": packet["token_budget"],
            "counts": packet["counts"],
        }
        if packet is not None
        else None,
        "memory": {
            "remembered": [item.id for item in turn["remembered"]],
            "recalled": len(turn["recalled"]),
            "forgotten": turn["forgotten"],
            "rejected": turn["rejected"],
            "limited": turn["limited"],
        },
        "duration_ms": int((time.perf_counter() - started) * 1000),
        "audit_chain_head": chain["head"],
        "audit_chain_valid": chain["valid"],
        "not_verified": (
            "Local mode: every agent is deterministic and no model is called. Plan decisions are "
            "recommendations, not verified Azure capacity or prices. No deployment runs."
        ),
    }
