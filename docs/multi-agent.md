# Multi-agent team — how the orchestration works

The agent team turns one user message into one answer through six small
agents. Each agent does one job and passes a short handoff packet to the next.
The full trace, every handoff, and the plan (if any) come back in one response,
and the run is one audit event in the SHA-256 hash chain.

Local mode is deterministic: no model is called and no network call leaves the
process. The same message and memory give the same plan hash and the same
context hash.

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
    C -->|plan route only| L[Planner agent]
    C --> S[Synthesizer agent]
    L --> S
    S --> A[Answer + trace + audit event]
```

## The six agents

| Agent | Job | Tools it uses (real functions) | Hands off to |
| --- | --- | --- | --- |
| Policy | Secret guard before any worker runs | `looks_sensitive` | Router |
| Router | Classify: memory turn, deployment plan, or blocked | keyword + audience heuristic | Memory |
| Memory | The harness turn: extract, remember, supersede, recall, forget | `run_turn` (same code as `POST /v1/memory/turn`) | Context |
| Context | Build the token-budgeted context packet, read-only | `preview_context` (same code as `POST /v1/memory/context`) | Planner or Synthesizer |
| Planner | Plain English to a Bicep plan. Proposes only | `plan_cloud` (same code as `POST /v1/cloud/plan`) | Synthesizer |
| Synthesizer | Join worker output into one answer | pure function | none |

## Routes

| Route | When | Planner runs? | Context packet? |
| --- | --- | --- | --- |
| `memory` | Default: a chat message, a preference, a question | No (skipped) | Yes |
| `plan` | Message asks for a deployment or names users, region, workload, or networking | Yes (blocked on injection) | Yes |
| `blocked` | Message looks like a credential | No (skipped) | No (skipped) |
| `plan` with a refusal | The planner refuses an injection phrase | Blocked; no plan, no `plans_created` counter | Yes |

Hops are bounded: `TEAM_MAX_HOPS = 5`. A plan run uses all five handoffs
(policy → router → memory → context → planner → synthesizer). A memory run
uses four. A blocked run uses two.

## API

```bash
# Roster: agents, roles, tools, protocol, hop limit
curl -s http://localhost:8000/v1/agents/team

# One message through the team
curl -s -X POST http://localhost:8000/v1/agents/run \\
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \\
  -H "Content-Type: application/json" \\
  -d '{"message": "We need a chat assistant for 800 users in the EU with private networking"}'
```

The response has `run_id`, `route`, `answer`, `agents` (one step per agent with
status, detail, handoff target, summary, and ms), `handoffs`, `hops`,
`max_hops`, `plan` (or `null`), `context` (`context_hash`, budget, counts, or
`null`), `memory` (ids remembered, recall count, forgotten, rejected, limited),
`duration_ms`, `audit_chain_head`, `audit_chain_valid`, and `not_verified`.

Statuses: `ok`, `skip` (not needed for this route), `warn` (continued with a
limit or a failed optional step), `blocked` (policy, secret, or injection).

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
  plan hash, and context hash. `GET /v1/memory/audit/verify` stays valid.

## Console

The **Agent team** tab lists the roster, sends a message to
`POST /v1/agents/run`, and replays the trace: each agent card lights up in
order, the handoff lines appear, and the answer, plan summary, context budget,
and audit chain state show in one panel. The replay is visual only; the
backend runs the whole team in one request.

## What is not verified

- No language model is called in local mode. A model-backed synthesizer that
  writes the final answer is planned (see `docs/architecture-next.md`, N6).
- The router is a keyword heuristic, not a classifier. A misrouted message
  falls back to the memory route; the trace shows the route that was taken.
- Latency numbers (`ms`, `duration_ms`) are local process times, not Azure
  regional latency or model latency.

## Tests

`src/api/tests/test_orchestrator.py` covers the roster, the router heuristic,
all three routes, handoffs and the hop budget, isolation per user, audit and
counters, injection refusal, secret refusal, and input validation.
