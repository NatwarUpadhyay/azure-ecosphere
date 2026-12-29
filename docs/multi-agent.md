# Multi-agent team — how the orchestration works

The agent team turns one user message into one answer through six small
agents. Each agent does one job and passes a short handoff packet to the next.
The full trace, every handoff, and the plan (if any) come back in one response,
and the run is one audit event in the SHA-256 hash chain.

Local mode is deterministic by default: no model is called and no network call
leaves the process. The same message and memory give the same plan hash and the
same context hash. v1.6.0 adds five runtime controls (items N6–N10 in
[architecture-next.md](architecture-next.md)): an optional model synthesizer,
parallel context and planner workers, hop checkpoints with resume, a depth-1
helper, and per-agent tool allow-lists.

## Flow

```mermaid
flowchart LR
    U[User message] --> P[Policy agent]
    P -->|pass| R[Router agent]
    P -->|secret| R
    R -->|memory route| M[Memory agent]
    R -->|plan route| M
    R -->|blocked route| M
    M --> C[Context agent]
    M -.->|helper_depth 1| H[Memory helper depth 1]
    C -->|plan route only| L[Planner agent]
    C --> S[Synthesizer agent]
    L --> S
    S --> A[Answer + trace + audit event]
```

For a plan route, the context and planner workers run at the same time (fan-out)
after the memory agent. The trace still lists context before planner, and the
hop count is still 5.

## The six agents

| Agent | Job | Tool it calls through the allow-list | Credential scope | Hands off to |
| --- | --- | --- | --- | --- |
| Policy | Secret guard before any worker runs | `secret_guard` (`looks_sensitive`) | `policy:guardrail` | Router |
| Router | Classify: memory turn, deployment plan, or blocked | `intent_router` (keyword + audience rule) | `router:classify-only` | Memory |
| Memory | The harness turn: extract, remember, supersede, recall, forget | `run_turn` (same code as `POST /v1/memory/turn`) | `memory:read-write` | Context |
| Context | Build the token-budgeted context packet, read-only | `preview_context` (same code as `POST /v1/memory/context`) | `memory:read-only` | Planner or Synthesizer |
| Planner | Plain English to a Bicep plan. Proposes only | `build_plan` (same code as `POST /v1/cloud/plan`) | `planner:propose-only` | Synthesizer |
| Synthesizer | Join worker output into one answer | `compose_answer`; optional model call | `answer:compose` | none |

The memory helper is not one of the six agents and is not a handoff. It runs
at depth 1, only when the request sets `helper_depth: 1`, and its allow-list
has one tool: `recall_preview` (read-only recall) under `memory:read-only`.
A helper cannot spawn another helper: depth 2 or more is refused with HTTP 400
and the detail "Sub-agent depth 2 exceeds the limit of 1. A helper cannot spawn
another helper."

## Routes

| Route | When | Planner runs? | Context packet? |
| --- | --- | --- | --- |
| `memory` | Default: a chat message, a preference, a question | No (skipped) | Yes |
| `plan` | Message asks for a deployment or names users, region, workload, or networking | Yes, in parallel with context (blocked on injection) | Yes |
| `blocked` | Message looks like a credential | No (skipped) | No (skipped) |
| `plan` with a refusal | The planner refuses an injection phrase | Blocked; no plan, no `plans_created` counter | Yes |

Hops are bounded: `TEAM_MAX_HOPS = 5`. A plan run uses all five handoffs
(policy → router → memory → context → planner → synthesizer). A memory run
uses four. A blocked run uses three (policy → router → memory → context, then
context, planner, and synthesizer are skipped without a handoff). A helper does
not add a handoff.

## API

```bash
# Roster: agents, roles, tools, credential scopes, protocol, hop limit
curl -s http://localhost:8000/v1/agents/team

# One message through the team (helper_depth is 0 by default; 1 allows one helper)
curl -s -X POST http://localhost:8000/v1/agents/run \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"message": "We need a chat assistant for 800 users in the EU with private networking", "helper_depth": 1}'

# Recent saved runs for this user; resume one from its last hop (or load a completed one)
curl -s http://localhost:8000/v1/agents/runs -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482"
curl -s -X POST http://localhost:8000/v1/agents/runs/<run_id>/resume \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482"

# Tool guard: check one agent-to-tool call (a denied call is audited)
curl -s -X POST http://localhost:8000/v1/agents/tools/check \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"agent": "context", "tool": "build_plan"}'
```

The run response has `run_id`, `orchestrator_version` (`"2"`), `route`,
`answer`, `answer_source` (`deterministic`, `model`, or `model_fallback`),
`answer_model`, `agents` (one step per agent with status, detail, handoff
target, summary, and ms), `handoffs`, `hops`, `max_hops`, `plan` (or `null`),
`context` (`context_hash`, budget, counts, or `null`), `memory` (ids
remembered, recall count, forgotten, rejected, limited), `fanout`
(`mode: parallel` with workers `context` and `planner` on a plan run, else
`sequential`), `subagents`, `max_depth` (1), `resumed`, `checkpoint`, and
`duration_ms`, `audit_chain_head`, `audit_chain_valid`, `not_verified`.

Statuses: `ok`, `skip` (not needed for this route), `warn` (continued with a
limit or a failed optional step), `blocked` (policy, secret, or injection).

## Runtime controls (N6–N10)

### Model synthesizer (N6)

The synthesizer is the only agent that calls a model. Set
`ECOSPHERE_FOUNDRY_ENDPOINT` (and deployment/key or managed identity) to turn
it on. The model gets the user message, the worker draft, the plan id, hash,
status and approval rule, and the context budget. The answer is returned with
`answer_source: "model"` and `answer_model`. Without a model, the draft is
returned unchanged and `answer_source` is `"deterministic"`. If the model call
fails, the deterministic draft is returned, `answer_source` is
`"model_fallback"`, and the synthesizer step is `warn`. Blocked runs and
planner refusals never call the model. Counters: `agent_model_answers`,
`agent_model_fallbacks`.

### Parallel fan-out (N7)

On a plan route, after the memory hop, the context worker and planner worker
run in a two-thread pool. The audit log takes a lock, so both workers can write
their audit events without breaking the hash chain. Both results are then
recorded in the fixed order context → planner, so `agents` and `handoffs` keep
the same shape and `hops` stays 5. The test slows each worker by 200 ms and
asserts the plan run takes less than 360 ms (sequential would take 400 ms or
more). This is a local wall-clock check, not an Azure latency measurement.

### Checkpoints and resume (N8)

After each hop the run saves a JSON checkpoint with the run id, tenant, user,
message, route, steps, handoffs, helper records, memory turn summary (answer
and ids), context packet, plan, fan-out mode, and status. Local mode keeps up
to 50 checkpoints per user in memory. Set `ECOSPHERE_CHECKPOINT_DIR` to write
one `run_<id>.json` file per run so a new API process can resume. Checkpoints
are scoped by tenant and user: another user gets 404.

`GET /v1/agents/runs` lists recent runs. `POST /v1/agents/runs/{run_id}/resume`
loads the latest checkpoint and runs only the missing agents. The memory agent
is skipped when its turn was saved, so resume does not write memory again.
`agents.run` is recorded once per run id even if a crash happens after the
audit event. A completed run returns its saved result without re-running.
The crash test fails the planner once, restarts the file store, resumes, and
asserts the handoffs match a clean reference run.

### Depth-1 helper (N9)

With `helper_depth: 1`, the memory agent spawns one read-only recall helper
after the harness turn. The response lists it in `subagents` with `agent:
"memory.helper"`, `parent: "memory"`, `depth: 1`, `tool: "recall_preview"`,
`credential: "memory:read-only"`, and a candidate count. The helper does not
add a handoff, so hops stay at 4 for a memory run and 5 for a plan run. The
blocked route never spawns a helper. `helper_depth: 2` returns 400 with a clear
detail; `-1` fails request validation (422). Counter: `subagent_calls`.

### Tool allow-lists and credential scopes (N10)

All workers call service functions through `AgentToolbox`. Each agent has an
allow-list and a credential scope label (table above). A call outside the
allow-list raises `ToolNotAllowedError`, records `agents.tool_denied` with the
agent, tool, allow-list, and reason, and increments `tool_denials`. The
`POST /v1/agents/tools/check` endpoint reports allowed or denied for one call;
a denied probe is audited. The allow-list is enforced in code, not by prompt
text. The credential scopes are labels on a shared local process: in Azure,
per-agent managed identities or scoped tokens are still a deployment task.

## Safety rules

- **No agent deploys.** The planner proposes; a second user must approve the
  plan hash; a person runs `azd`. The approval rule is in the plan response.
- **Secrets stop at policy.** A secret-like message is refused and audited by
  the memory agent; context and planner never see it.
- **Prompt injection is refused by the planner.** No plan is created and the
  `plans_created` counter stays unchanged.
- **The team shares the same code as the single endpoints.** The memory,
  context, and planner agents call the service functions, so an eval or test
  that passes for one endpoint also covers the team path.
- **One audit event per run:** `agents.run` with route, hops, per-agent status,
  plan hash, context hash, answer source, parallel flag, and helper count.
  `GET /v1/memory/audit/verify` stays valid.

## Console

The **Agent team** tab lists the roster with each agent's tool and credential
scope. It sends a message to `POST /v1/agents/run` and replays the trace: each
agent card lights up in order, the handoff lines appear, and the answer, plan
summary, context budget, and audit chain state show in one panel. The replay
is visual only; the backend runs the whole team in one request.

v1.6.0 adds working controls to the same tab:

- **One helper** checkbox: sends `helper_depth: 1` and shows the helper card.
- Answer pills: `deterministic`, `model · <deployment>`, or `model fallback`,
  plus `parallel fan-out` and `resumed` when they apply.
- **Run checkpoints** list: `Load run` or `Resume run` calls the resume endpoint
  and shows the saved result.
- **Tool allow-lists**: `Test allowed call` and `Test denied call` call the
  check endpoint and show the scope and decision.

## What is not verified

- The model synthesizer is tested with a fake model, not a live Microsoft
  Foundry deployment. `answer_source: model` from a real Foundry model is not
  verified here.
- Parallel fan-out wall time is measured in local threads, not on Azure
  Container Apps. Two workers share one process; there is no distributed queue.
- Checkpoints are local memory or files. They are not a distributed workflow
  store and do not survive a container replacement unless the directory is on
  durable storage.
- Credential scopes are labels on one process. Per-agent Entra identities or
  scoped tokens at the gateway are not implemented.
- The router is a keyword heuristic, not a classifier. A misrouted message
  falls back to the memory route; the trace shows the route that was taken.
- Latency numbers (`ms`, `duration_ms`) are local process times, not Azure
  regional latency or model latency.

## Tests

`src/api/tests/test_orchestrator.py` (13 tests) covers the roster, the router
heuristic, all three routes, handoffs and the hop budget, isolation per user,
audit and counters, injection refusal, secret refusal, and input validation.
`src/api/tests/test_agent_runtime.py` (18 tests) covers model synthesis,
fallback and blocked-route skip, parallel fan-out timing/order, checkpoint
round-trip/crash-resume/HTTP resume, helper depth 1 and recursion refusal,
allow-list denials, unknown agents/tools, and the tool-check endpoint.
