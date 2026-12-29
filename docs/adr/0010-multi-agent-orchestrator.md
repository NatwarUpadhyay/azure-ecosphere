# ADR 0010 — Bounded multi-agent orchestrator with explicit handoffs

- **Status:** Accepted
- **Date:** 2026-12-29
- **Release:** v1.5.0

## Context

Users and reviewers asked for a multi-agent architecture, not only a single
harness turn. A general agent framework would add a model dependency, a
planner loop, and unbounded cost. Ecosphere's value is governed memory,
visible context, and proof; the multi-agent layer must keep those properties
and stay honest in local mode.

## Decision

Add one deterministic orchestrator (`src/api/app/orchestrator.py`) with six
agents in a fixed order: policy, router, memory, context, planner,
synthesizer. Each agent is a thin wrapper around an existing service function
(`run_turn`, `preview_context`, `plan_cloud`). Every hop writes a handoff
record. Hops are capped at five (`TEAM_MAX_HOPS`). The whole run is one audit
event (`agents.run`) in the hash chain. The team never deploys; the planner
agent only proposes and requires a second-user approval.

## Alternatives considered

| Option | Why not |
| --- | --- |
| A model-driven planner that picks agents at runtime | Needs a model, is non-deterministic, and cannot be tested offline. A heuristic router plus a trace shows the decision and can be replaced later (N6 in `docs/architecture-next.md`). |
| A framework (LangGraph, Semantic Kernel, AutoGen) as the core | Adds a heavy dependency and hides the loop from readers. The orchestrator is about 300 lines and uses only the standard library. |
| Parallel fan-out to all agents on every message | A plan request would always pay for the planner; a secret would reach every worker. Sequential handoffs with a route keep the safety order visible. |
| Let the orchestrator retry or self-approve | Breaks the human approval rule. Retries and approval belong to a human and to the existing `/v1/cloud/plan/approve` endpoint. |

## Consequences

- One new module, two new routes (`GET /v1/agents/team`, `POST /v1/agents/run`),
  two new counters (`agent_runs`, `agent_handoffs`), one new console tab.
- The team reuses tested code paths; the single endpoints are unchanged.
- The trace shape (`agents`, `handoffs`) is a stable contract for the console
  and for future tools. Adding an agent means adding a step and a test.
- Limits: no model-written synthesis, no parallel workers, no cross-run
  checkpointing. Those are listed as N6, N7, and N8 in
  `docs/architecture-next.md`.

## Links

- Design and API: `docs/multi-agent.md`
- Next 60 architectural changes: `docs/architecture-next.md`
- Tests: `src/api/tests/test_orchestrator.py`
- Related: ADR 0007 (planner never deploys), ADR 0008 (hash-chained audit)
