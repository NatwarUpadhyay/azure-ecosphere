# ADR 0011 — Hardened agent runtime: model synthesizer, fan-out, checkpoints, helper depth, tool allow-lists

- **Status:** Accepted
- **Date:** 2026-12-29
- **Release:** v1.6.0

## Context

v1.5.0 shipped a deterministic six-agent team. The next five items in
`docs/architecture-next.md` (N6–N10) add optional model synthesis, parallel
workers, resumable runs, a bounded helper sub-agent, and per-agent tool
allow-lists. Each must keep the local path deterministic, work with no Azure
account, and keep the hop limit, audit chain, and "no deploy" rule intact.

## Decision

1. **Model synthesizer (N6).** The synthesizer agent owns the only model call
   in a team run. When a model is configured, it rewrites the worker draft and
   the response marks `answer_source: model`. Without a model the draft is
   unchanged and `answer_source: deterministic`. A model failure returns the
   draft, marks `answer_source: model_fallback`, and sets the synthesizer step
   to `warn`. Blocked and planner-refused runs never call the model.
2. **Parallel fan-out (N7).** For a plan request, the context and planner
   workers run in a two-thread pool. The trace keeps the fixed context-then-
   planner order, the hop count stays 5, and the audit log is locked so two
   workers cannot break the hash chain. The response reports
   `fanout: {mode: "parallel", workers: ["context", "planner"]}`.
3. **Hop checkpoints (N8).** Each hop saves a JSON checkpoint (route, steps,
   handoffs, memory turn summary, context packet, plan) to a checkpoint store.
   In-memory is the local default; `ECOSPHERE_CHECKPOINT_DIR` writes one file
   per run so a new process can resume. Resume skips completed agents, keeps
   the original handoff summaries, and records the `agents.run` audit event
   once. Completed runs resume idempotently and return the saved result.
4. **Helper sub-agent (N9).** The memory agent may spawn one read-only recall
   helper at depth 1 when the request sets `helper_depth: 1`. A helper cannot
   spawn another helper; depth 2 or more is refused with a clear 400 detail.
   Helpers are not handoffs, so the hop count does not change.
5. **Scoped tools (N10).** Every agent calls service functions through
   `AgentToolbox`, which checks a per-agent allow-list and attaches a
   credential scope label. A call outside the allow-list raises
   `ToolNotAllowedError`, writes `agents.tool_denied` to the audit chain, and
   increments `tool_denials`. `POST /v1/agents/tools/check` tests one call.

## Alternatives considered

| Option | Why not |
| --- | --- |
| A model-driven router or planner loop | Non-deterministic, needs a model for every run, and cannot be tested offline. The router stays a heuristic; only the final synthesis is optional model work. |
| Fan out every agent on every message | Would send secrets to workers and waste planner work on memory turns. Only context and planner are independent on a plan route. |
| A durable workflow engine (Durable Functions, Temporal) | Too heavy for the local reference stack. The checkpoint interface leaves room for a durable store later. |
| Let helpers recurse freely | Unbounded cost and traces. One helper at depth 1 is enough for a read-only preview and is easy to audit. |
| Trust each worker to call any service function | A prompt bug or future tool loop could call the planner or write memory from a read-only agent. The allow-list is enforced in code. |

## Consequences

- Three new routes (`GET /v1/agents/runs`, `POST /v1/agents/runs/{id}/resume`,
  `POST /v1/agents/tools/check`), five new counters (`agent_model_answers`,
  `agent_model_fallbacks`, `agent_resumes`, `subagent_calls`, `tool_denials`).
- The response adds `answer_source`, `answer_model`, `fanout`, `subagents`,
  `max_depth`, `resumed`, and `checkpoint`; existing keys keep their shape.
- The audit log now takes a re-entrant lock because fan-out workers record
  events at the same time.
- Limits: checkpoints are local files or memory, not a distributed workflow
  store; parallel timing is only measured locally, not on Azure; the model
  synthesizer is tested with a fake model, not a live Foundry deployment.

## Links

- Design and API: `docs/multi-agent.md`
- Next 60 architectural changes: `docs/architecture-next.md` (N6–N10)
- Tests: `src/api/tests/test_agent_runtime.py`
- Related: ADR 0010 (orchestrator), ADR 0008 (hash-chained audit)
