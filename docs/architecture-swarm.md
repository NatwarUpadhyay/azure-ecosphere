# Architecture swarm — 60 agents, 30 demands

The console has a ninth tab, **Architecture** (beside **Agent ops** in v2.0.0).
Press **Run 60 architects** and 60 architecture reviewer agents review the
product from live local state.
Each agent gives one specific finding and demands two items from the
architecture demand catalog `A01`–`A30`. The swarm ranks the demands by
weighted demand.

- [High-level design](architecture/hld.md)
- [Low-level design](architecture/lld.md)
- [Modern agent concepts](architecture/agent-concepts.md)
- [ADR 0014](adr/0014-architecture-swarm-and-design-docs.md)
- Code: `src/api/app/arch_swarm.py`, `src/api/console-ui/src/components/ArchPanel.jsx`

## How an agent works

Every agent is a fixed record:

| Field | Meaning |
| --- | --- |
| `id` | `AR01`–`AR60` |
| `name` | Persona name (fictional) |
| `role` | Job title for the review lens |
| `discipline` | One of 12 disciplines, 5 agents each |
| `severity` | `high` (weight 3), `medium` (2), `low` (1) |
| `conviction` | 0.5–1.0 confidence |
| `finding` | One specific finding about the current build, at least 40 characters |
| `demands` | Exactly two demand ids from `A01`–`A30` |

The swarm is **not** 60 language-model calls. It is a deterministic review
engine: fast, free, testable, and isolated per tenant and user.

## Disciplines

| Discipline | Agents | Focus |
| --- | --- | --- |
| HLD and C4 | AR01–AR05 | Context, container, component, trust boundaries, docs map |
| LLD and code design | AR06–AR10 | Data model, turn sequence, recall, orchestration, audit, MCP |
| Agentic AI architecture | AR11–AR15 | Run lifecycle, concept map, gaps, protocols, streaming |
| Memory and data | AR16–AR20 | ER model, dedupe, contradiction candidates, episodic summaries, tokenizer |
| Context and retrieval | AR21–AR25 | Packet assembly, RAG, caching, concept honesty |
| Evals and quality | AR26–AR30 | Eval flow, rubric gate, quality map, approval states |
| Security and agent identity | AR31–AR35 | Header trust, swarm isolation, approvals, audit, Entra Agent ID |
| Protocols and interoperability | AR36–AR40 | MCP vs A2A, streaming, registry, webhooks |
| Reliability and durable execution | AR41–AR45 | Checkpoints, resume, side effects, lifecycle, console state |
| Observability and FinOps | AR46–AR50 | OTel GenAI, audit vs traces, cost, docs map |
| Azure and enterprise architecture | AR51–AR55 | Deployment topology, gateway identity, OTel, module map |
| Developer experience and docs | AR56–AR60 | Architecture swarm tab, docs map, concepts, standards |

## Demand catalog A01–A30

**Shipped in v2.0.0 (25):** A01–A20 shipped in v1.9.0; A24, A25, A26, A27,
and A30 shipped in v2.0.0. Each points to a real doc or code file.

| ID | Demand | Area | Where |
| --- | --- | --- | --- |
| A01 | C4 level 1 system context diagram | HLD | `docs/architecture/hld.md` |
| A02 | C4 level 2 container diagram | HLD | `docs/architecture/hld.md` |
| A03 | C4 level 3 component diagram for the API | HLD | `docs/architecture/hld.md` |
| A04 | Deployment topology and trust boundaries | HLD | `docs/architecture/hld.md` |
| A05 | Agent run lifecycle: sequence and state machine | HLD/LLD | `docs/architecture/hld.md` |
| A06 | Memory data model and entity relationships | LLD | `docs/architecture/lld.md` |
| A07 | One turn: low-level request sequence | LLD | `docs/architecture/lld.md` |
| A08 | Recall scoring and ranking flow | LLD | `docs/architecture/lld.md` |
| A09 | Context packet assembly and drop rules | LLD | `docs/architecture/lld.md` |
| A10 | Multi-agent orchestration and handoff protocol | LLD | `docs/architecture/lld.md` |
| A11 | Checkpoint save and resume sequence | LLD | `docs/architecture/lld.md` |
| A12 | Audit hash-chain verification flow | LLD | `docs/architecture/lld.md` |
| A13 | MCP tool call path and allow-list enforcement | LLD | `docs/architecture/lld.md` |
| A14 | Plan approval state machine | LLD | `docs/architecture/lld.md` |
| A15 | Eval gate flow and golden-set runner | LLD | `docs/architecture/lld.md` |
| A16 | Modern AI agent concepts mapped to code | Concepts | `docs/architecture/agent-concepts.md` |
| A17 | Protocol and standards status table | Concepts | `docs/architecture/agent-concepts.md` |
| A18 | Architecture review swarm module and API | Swarm | `src/api/app/arch_swarm.py` |
| A19 | Architecture swarm console tab | Console | `src/api/console-ui/src/components/ArchPanel.jsx` |
| A20 | Architecture docs map and ADR index | Docs | `docs/architecture.md`, `docs/README.md` |

**Proposed (5):** not built. No date and no promise.

| ID | Demand | Area | Source |
| --- | --- | --- | --- |
| A21 | Real tokenizer and prompt-cache-friendly context | Context | N19, N27 |
| A22 | Contradiction detection and semantic dedupe | Memory | N20, N22 |
| A23 | Episodic session summaries | Memory | N23 |
| A28 | Model-graded rubric eval gate | Evals | N59, R10 |
| A29 | Agent registry in config with versioned rosters | Agent runtime | N11 |

**Shipped in v2.0.0 (A24–A27, A30):**

| ID | Demand | Area | Where |
| --- | --- | --- | --- |
| A24 | OpenTelemetry GenAI trace export | Observability | `src/api/app/otel.py`, `docs/agent-interop-and-ops.md` |
| A25 | A2A agent-to-agent endpoint | Protocols | `src/api/app/a2a.py`, `docs/agent-interop-and-ops.md` |
| A26 | Entra Agent ID and per-agent identity tokens | Security | `src/api/app/agent_identity.py`, `docs/agent-interop-and-ops.md` |
| A27 | Idempotency keys and signed webhooks | Reliability | `src/api/app/idempotency.py`, `src/api/app/webhooks.py`, `docs/agent-interop-and-ops.md` |
| A30 | SSE streaming run trace | Reliability | `src/api/app/main.py`, `src/api/console-ui/src/components/OpsPanel.jsx` |

## Ranking

```text
demand_score(demand) = SUM over demanding agents of
    severity_weight[agent.severity] × agent.conviction × (1.5 if focus matches agent else 1.0)
```

Ties sort by demand count, then demand id. With an empty `focus`, no agent is
boosted. `focus: "A25"` (or `"protocols"`, `"memory"`, `"trust boundary"`)
boosts matching agents and raises the demands they vote for. Matching checks
the agent's name, role, discipline, finding, and demand ids, so three-character
ids like `A24` match because the minimum token length is three.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/v1/arch/swarm` | Roster of 60 agents, the A01–A30 demand catalog, counts by discipline and status |
| `POST` | `/v1/arch/review` | Body `{"focus": ""}`. Run all 60 agents, rank the 30 demands, return verdict and reviews |

- Identity: `X-Ecosphere-Tenant` and `X-Ecosphere-User` headers, same as
  every other route.
- `focus` is optional, max 200 characters. Longer input gets `422`.
- Each review run writes one audit event `arch.swarm.run` with the run id,
  agent count, focus, top demand, and high-severity count, and increments
  `arch_swarm_runs` and `arch_agent_reviews` counters.
- Canned example:

```bash
curl -s -X POST http://127.0.0.1:8000/v1/arch/review \
  -H 'Content-Type: application/json' \
  -H 'X-Ecosphere-Tenant: contoso' \
  -H 'X-Ecosphere-User: u_482' \
  -d '{"focus":"A25"}' | python -m json.tool | head -40
```

## Console tab

The **Architecture** tab shows:

1. A focus input and **Run 60 architects** button.
2. Pills for agents, demands, shipped count, proposed count, high severity,
   run id, and focus matches.
3. The verdict with the top three demands.
4. The ranked demand list. Each row shows rank, id, title, area, status pill
   (`shipped` in green, `proposed` in amber), pillar, demand score, why, doc
   path, and demanding agent ids after a run.
5. All 60 agent cards with id, name, role, discipline, severity, conviction,
   finding, and demand chips. A **Show top 12** control collapses the list
   after a run.

The panel keeps its state when you switch tabs, like every other console panel.

## Honesty rules

- Shipped means the file exists in this release and tests or docs checks cover
  it. Proposed means not built.
- The swarm never claims live Azure deploy, failover, measured cost,
  certifications, or customers.
- The findings are deterministic review text, not model output and not an
  audit by an external firm.
- A high demand score is not proof that the demand is the most valuable work.
  It only reflects this fixed roster's severity and conviction.

## Tests

- `src/api/tests/test_arch_swarm.py`: roster shape, 12 disciplines of 5, all
  30 demands covered, the 25 shipped / 5 proposed split, ranking order, focus
  boost, audit event and counters, isolation, validation, 42 OpenAPI paths,
  and release wiring.
- `src/api/console-ui/src/test/ArchPanel.test.jsx`: roster load, run with
  focus, demand list, collapse and expand, error path.
- Browser check in the release checklist for v2.0.0.
- `src/api/tests/test_platform.py` and `src/api/console-ui/src/test/OpsPanel.test.jsx`
  cover the five demands A24, A25, A26, A27, and A30 that shipped in v2.0.0.
