# Changelog

All notable changes to Ecosphere are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [2.0.0] — 2026-12-30

**Agent interoperability and operations: SSE traces, idempotency keys, signed
webhooks, per-agent identities, an A2A-shaped endpoint, and OTLP GenAI export.**

- **A30 SSE run trace:** `POST /v1/agents/run/stream` sends `run.started`,
  `agent.step` per hop, `run.completed` with the full result, or `run.error`.
  The orchestrator accepts an `on_step` callback, so the trace is live.
- **A27 Idempotency keys and signed webhooks:** `Idempotency-Key` on mutating
  `/v1` calls replays the first 2xx response for 24 hours with
  `Idempotent-Replayed: true`, returns 409 for a different body or an in-flight
  duplicate, and is counted as `idempotent_replays`. Webhook routes
  `POST/GET/DELETE /v1/webhooks` and `POST /v1/webhooks/{id}/test` register up
  to three receivers per user; deliveries carry `X-Ecosphere-Signature:
  t=<unix>,v1=<hex>` using HMAC-SHA256 over the timestamp and raw body.
- **A26 Agent identity:** `GET /v1/agents/identities` returns a per-tenant
  blueprint id and a stable id per team agent. `POST /v1/agents/identity/token`
  issues a short-lived local HS256 token and `POST /v1/agents/identity/verify`
  checks signature, issuer, audience, expiry, tenant, user, subject, and
  blueprint. Entra labels are manifest only; live Entra Agent ID is not
  verified.
- **A25 A2A:** `GET /.well-known/agent-card.json` publishes the card and
  `POST /a2a` handles JSON-RPC `message/send`, `message/stream`, and
  `tasks/get` over the existing bounded team. This is a working A2A-shaped
  subset, not a certified implementation; no external A2A client is verified.
- **A24 OpenTelemetry GenAI export:** every team run records OTLP/HTTP JSON
  spans with GenAI-style attributes. `GET /v1/observability/genai` returns the
  payload; `POST /v1/observability/export` sends it to
  `ECOSPHERE_OTEL_ENDPOINT/v1/traces` when configured, else returns
  local-only status. A live collector or Azure Monitor export is not verified.
- **Console:** ninth tab, **Agent ops**, with six live panels: SSE stream,
  idempotency replay check, signed webhooks, agent identities, A2A card and
  message, and OTel traces. It keeps state on tab switch.
- **Architecture swarm:** demands A24, A25, A26, A27, and A30 move from
  `proposed` to `shipped`; 25 shipped and 5 proposed remain (A21, A22, A23,
  A28, A29). API paths rise from 31 to 42.
- **Docs and metadata:** [docs/agent-interop-and-ops.md](docs/agent-interop-and-ops.md),
  ADR 0015, features F107–F112, roadmap R22, and updates to the HLD, LLD,
  agent concepts, architecture swarm, README, and release checklist.
- **Gates:** 355 backend tests (was 341) + 66 frontend tests in 9 files (was
  53 in 8), 421 total; 112 features (was 106); 15 ADRs (was 14); 42 OpenAPI
  paths (was 31); memory eval 6/6; planner eval 12/12; docs check; console
  bundle 102.0 kB JS / 10.3 kB CSS gzip, inside the 110/15 kB budget.
- **Not verified:** live Microsoft Entra Agent ID provisioning or
  Entra-issued tokens, external A2A clients or official conformance, a real
  webhook receiver, a shared multi-replica idempotency store, a live
  OpenTelemetry collector or Azure Monitor export, live `azd up`, live
  Foundry/Search/Cosmos calls, failover, cost per 1,000 turns, certifications,
  and paying customers. Pricing is still proposed; there are zero paying
  customers.
- **Release:** https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v2.0.0

## [1.9.0] — 2026-12-29

**Architecture swarm of 60 agents plus the HLD, LLD, and modern agent concepts pack.**

- **Architecture swarm:** 60 reviewer agents `AR01`–`AR60` across 12 disciplines
  (HLD/C4, LLD, agentic AI, memory/data, context/retrieval, evals,
  security/identity, protocols, reliability, observability/FinOps,
  Azure/enterprise, developer experience/docs). Each gives one finding and
  votes on 30 architecture demands `A01`–`A30`: 20 shipped in v1.9.0 and 10
  proposed. API: `GET /v1/arch/swarm`, `POST /v1/arch/review` with optional
  `focus`; audit event `arch.swarm.run`; counters `arch_swarm_runs` and
  `arch_agent_reviews`.
- **Console:** eighth tab, **Architecture**, with a focus input, Run 60
  architects, verdict, ranked demand list with shipped/proposed pills and doc
  paths, and 60 agent cards. Keeps state on tab switch.
- **Design docs:** `docs/architecture/hld.md` (C4 context, container, component
  views; run lifecycle; deployment and trust boundaries; data flow; approval
  sequence; quality attributes), `docs/architecture/lld.md` (ER model, turn
  and recall flows, context assembly, orchestration, checkpoints, audit
  chain, MCP, approvals, eval gate, swarm flow, error map, gaps), and
  `docs/architecture/agent-concepts.md` (honest shipped/partial/proposed/not
  here map for harness, ReAct, MCP, A2A, Entra Agent ID, OTel GenAI,
  LLM-as-judge, memory types, context engineering, RAG, guardrails, HITL, and
  durable execution).
- **Docs and metadata:** `docs/architecture-swarm.md`, ADR 0014, features
  F104–F106, roadmap R21, design-doc map in `docs/architecture.md`. Mermaid
  diagrams rise from 10 to 32.
- **Gates:** 341 backend tests (was 334) + 53 frontend tests in 8 files (was
  49 in 7), 394 total; 106 features (was 103); 14 ADRs (was 13); 31 OpenAPI
  paths (was 29); memory eval 6/6; planner eval 12/12; docs check (32 Mermaid
  diagrams, 3 SVG assets); console bundle 97.8 kB JS / 10.0 kB CSS gzip,
  inside the 110/15 kB budget.
- **Honest status:** the swarm is a deterministic review engine, not 60 model
  calls and not an external audit. Shipped demands name real files; proposed
  demands are not built. Pricing is still proposed, and there are **zero
  paying customers**.
- **Not verified:** live `azd up`, live Foundry/Search/Cosmos calls, failover,
  cost per 1,000 turns, certifications, paying customers, A2A or Entra Agent
  ID behavior, OpenTelemetry export, live-model eval quality, and external
  protocol compliance. Azure consumption is paid by the customer's own
  subscription.

## [1.8.0] — 2026-12-29

**Frontend test suite, investor pitch surface, pricing, buyers, agent loop, and student/ATS section.**

- **Frontend tests:** Vitest + Testing Library + jsdom suite with 49 tests in
  7 files covering the landing page, pitch sections, all seven console panels,
  the API client, and the app tab flow. Coverage thresholds are 70% for
  statements, branches, functions, and lines; CI runs `npm run test:coverage`
  before the build and size budget.
- **Landing sections:** YC-style pitch (problem, why now, wedge, business
  model, honest traction, ask), four customer segments, proposed pricing
  ($0 Community, $5,000 paid pilot, $1,500/month Team, $40,000+/year
  Enterprise), the shipped 7-step agent loop plus the multi-agent handoff loop
  (tool-calling loop marked roadmap R14), and a student section with a fork
  guide and ATS keywords mapped to real files.
- **Docs:** [docs/pitch-and-pricing.md](docs/pitch-and-pricing.md) and
  [ADR 0013](docs/adr/0013-frontend-tests-and-pitch-surface.md); features
  F101–F103; roadmap R20. The existing VC swarm and 50 founder features are
  unchanged.
- **Gates:** 334 backend tests (was 333) + 49 frontend tests
  (was 0), 383 total; 103 features (was 100); 13 ADRs (was 12); 30 API
  routes; memory eval 6/6; planner eval 12/12; docs check; Bicep compile;
  console bundle 96.9 kB JS / 10.0 kB CSS gzip, inside the 110/15 kB budget.
- **Honest status:** pricing is a proposed 2026 model, not a validated market
  price and not a quote. There are **zero paying customers** today. Azure
  consumption is paid by the customer's own subscription.
- **Not verified:** live `azd up`, live Foundry/Search/Cosmos calls, failover,
  cost per 1,000 turns, certifications, paying customers, willingness to pay at
  these prices, market size, and the effect of ATS keywords on any real hiring
  pipeline. Critic personas are fictional.

## [1.7.0] — 2026-12-29

**VC critic swarm and 50 founder features.**

- **50 VC critic agents (C01–C50):** each critic has a lens, fund archetype,
  severity, conviction, one sharp criticism, and two feature demands. Every
  one of the 50 features is demanded by at least one critic. `POST /v1/vc/critique`
  runs all 50 on live local state, ranks features by weighted demand
  (severity weight × conviction, focus boost 1.5×), writes one `vc.swarm.run`
  audit event, and counts `vc_swarm_runs` / `vc_critic_reviews`.
- **50 runnable founder features (V01–V50, catalog F51–F100):** evidence
  ledger, claim linter, traction snapshot, pillar scorecard, objection matrix,
  pricing/unit-economics/quote/ROI models, cost guard audit, security
  questionnaire, residency guard, redaction, threat model, compliance map,
  SLO view, incident runbook, backup plan, rate-limit simulator, dependency
  health, agent policy linter, tool audit, approval queue, eval trend, trace
  export, memory quality/duplicates/contradictions/retention/portability,
  quickstart, capability map, SDK snippets, curl collection, error catalog,
  pilot plan, buyer brief, security review pack, procurement checklist,
  positioning, launch checklist, content calendar, integration directory,
  partner kit, demo script, onboarding checklist, accessibility audit, mobile
  QA checklist, and pitch deck outline. Each runs via
  `POST /v1/vc/features/{id}/run` with honest defaults and a caveat.
- **Console:** seventh tab **VC swarm** with focus field, Run 50 critics,
  verdict, 50 ranked features with inline Run results, and 50 critic cards;
  strict CSP preserved, stacked phone layout.
- **Docs:** [docs/vc-swarm.md](docs/vc-swarm.md),
  [docs/founder-features.md](docs/founder-features.md),
  [ADR 0012](docs/adr/0012-vc-swarm-and-founder-features.md), features F50–F100,
  roadmap R17.
- **Gates:** 333 tests (was 316); 30 API routes (was 26); 12 ADRs (was 11);
  100 features (was 49); memory eval gate 6/6 and planner eval gate 12/12
  unchanged; docs check, Bicep compile, and console budget pass. Console
  bundle: 92.1 kB JS / 9.4 kB CSS gzip, inside the 110/15 kB budget.
- **Not verified:** live `azd up`, live Foundry/Search/Cosmos calls, failover,
  cost per 1,000 turns, certifications, paying customers, market size, and
  whether real investors agree with the 50 critics. Critic personas are
  fictional. Money and ROI outputs are assumption-driven models.

## [1.6.0] — 2026-12-29

Agent runtime hardening release: implements items N6–N10 from
`docs/architecture-next.md` — an optional model synthesizer, parallel fan-out
for the context and planner workers, per-hop checkpoints with resume, a
depth-1 helper sub-agent, and per-agent tool allow-lists with credential
scopes. Adds working console controls for each one.

**Release scope and honesty note.** Verified locally with no Azure account:
316 tests at 99% branch coverage, a 6-scenario memory eval gate, a 12-scenario
planner eval gate, a docs check, a gzip bundle-size budget, and the Agent team
tab checked in a real browser (helper run, checkpoint load, allowed and denied
tool probes). The Azure stack compiles with zero Bicep errors. A live `azd up`,
live Foundry/Search/Cosmos calls, failover, and cost per 1,000 turns are **not
verified yet** — see [docs/release-checklist.md](docs/release-checklist.md).
The model synthesizer is tested with a fake model, not a live Foundry
deployment. Parallel timing is measured in local threads, not on Azure.
Checkpoints are local memory or files, not a distributed workflow store.
Credential scopes are labels on one local process, not per-agent Entra
identities. There is no pricing, no paying customer, and no pilot ROI case
study yet.

### Added

- **Optional model synthesizer (N6):** the synthesizer agent writes the final
  answer from the worker handoffs when a Foundry model is configured and
  marks `answer_source: model`. Without a model the local output stays
  deterministic. A model failure falls back to the draft, marks
  `answer_source: model_fallback`, and sets the synthesizer step `warn`.
  Blocked runs and planner refusals never call the model. Counters:
  `agent_model_answers`, `agent_model_fallbacks`.
- **Parallel fan-out (N7):** on a plan route, the context and planner workers
  run in a two-thread pool. The trace keeps context before planner and hops
  stay at 5. The audit log is now thread-safe. The response reports `fanout`.
- **Run checkpoints and resume (N8):** each hop saves a JSON checkpoint
  (`src/api/app/checkpoints.py`). `GET /v1/agents/runs` lists recent runs and
  `POST /v1/agents/runs/{run_id}/resume` continues an interrupted run with the
  same handoff summaries or returns a completed result. In-memory by default;
  `ECOSPHERE_CHECKPOINT_DIR` writes one file per run for restart survival.
  `agents.run` is recorded once per run id. Counter: `agent_resumes`.
- **Depth-1 helper (N9):** `helper_depth: 1` lets the memory agent spawn one
  read-only `memory.helper` (`recall_preview`). Depth 2+ is refused with a
  clear 400 detail; helpers do not count as handoffs. Counter: `subagent_calls`.
- **Per-agent tool allow-lists and credential scopes (N10):** every worker
  calls tools through `AgentToolbox`; a call outside the allow-list raises,
  writes `agents.tool_denied`, and increments `tool_denials`.
  `POST /v1/agents/tools/check` probes one call (a denied probe is audited).
  `GET /v1/agents/team` exposes each agent's tools, credential scope, helper
  definition, and `max_depth`.
- **Agent team console controls:** helper checkbox, answer-source / parallel /
  resumed pills, helper card, checkpoint list with `Load run` / `Resume run`,
  and `Test allowed call` / `Test denied call` buttons with the credential
  scope shown.
- **Docs:** [ADR 0011](docs/adr/0011-agent-runtime-hardening.md); expanded
  [docs/multi-agent.md](docs/multi-agent.md); new feature rows F45–F49;
  N6–N10 marked shipped in `docs/architecture-next.md`.
- **18 runtime tests** (`src/api/tests/test_agent_runtime.py`): model answer,
  fallback, blocked skip, HTTP model config, parallel timing and order,
  checkpoint round-trip, crash-and-resume with a fresh file store, HTTP list
  and resume, helper depth, recursion refusal, allow-list denial, unknown
  agent/tool, and the tool-check endpoint.

### Changed

- 316 tests (was 298); 26 API routes (was 23); 11 ADRs (was 10); 49 features
  (was 44). Version 1.6.0 in the API, package, console, OpenAPI spec, and
  `azure.yaml`; refreshed console and share-card screenshots.
- Console bundle: 89.8 kB JS / 9.0 kB CSS gzip, inside the CI size budget.

### Known limits

- Live Foundry synthesis, Azure latency for fan-out, distributed checkpoint
  storage, and per-agent cloud identities are not verified. The next items in
  `docs/architecture-next.md` include streaming traces (N16), the handoff eval
  set (N14), per-agent retry (N15), and MCP `run_agent_team` (N13).
- `compose.yaml` and MCP client configs were not executed with real Docker
  Desktop, Claude Desktop, Cursor, or VS Code in this environment.

## [1.5.0] — 2026-12-29

Multi-agent release: a bounded six-agent team for one message, a new console
tab for it, and a snappier console. Also adds the 60-item next-architecture
list.

**Release scope and honesty note.** Verified locally with no Azure account:
298 tests at 99% branch coverage, a 6-scenario memory eval gate, a 12-scenario
planner eval gate, a docs check, a gzip bundle-size budget, and the console
checked in a real browser. The Azure stack compiles with zero Bicep errors. A
live `azd up`, live Foundry/Search/Cosmos calls, failover, and cost per 1,000
turns are **not verified yet** — see
[docs/release-checklist.md](docs/release-checklist.md). The agent team is
deterministic in local mode: no model is called, so it is not a model-written
multi-agent system. `compose.yaml` and the MCP client configs are checked as
files and JSON, not run with Docker Desktop or Claude Desktop here. There is
no pricing, no paying customer, and no pilot ROI case study yet.

### Added

- **Multi-agent orchestrator** (`src/api/app/orchestrator.py`): policy, router,
  memory, context, planner, and synthesizer agents in a fixed chain. Every hop
  writes a handoff record; hops are capped at 5 (`TEAM_MAX_HOPS`). No agent
  deploys: the planner proposes and a second user approves.
- **Agent API:** `GET /v1/agents/team` (roster, protocol, hop limit) and
  `POST /v1/agents/run` (message in; route, answer, per-agent trace, handoffs,
  plan, context budget, audit chain state out). One `agents.run` audit event
  per run; counters `agent_runs` and `agent_handoffs`.
- **Agent team console tab** (`TeamPanel.jsx`): roster cards with live
  statuses, handoff replay, answer with copy, plan card with approval rule,
  context budget bar, audit chain state, and buttons to open the matching tab.
- **State-preserving console tabs:** visited panels stay mounted and hidden,
  so switching tabs keeps the last result and fetches nothing new.
- **Working hero quickstart button:** copies the two-line quickstart and
  changes its label to "Copied — paste in a terminal".
- **New docs:** [docs/multi-agent.md](docs/multi-agent.md),
  [ADR 0010](docs/adr/0010-multi-agent-orchestrator.md), and
  [docs/architecture-next.md](docs/architecture-next.md) — 60 next
  architectural changes with pillar, size, and exit gate (N1–N5 shipped here).
- 13 orchestrator tests (`tests/test_orchestrator.py`): roster, router
  heuristic, all three routes, handoff budget, per-user isolation, audit and
  counters, injection refusal, secret refusal, validation, tight budget.

### Changed

- 298 tests (was 285); 23 API routes (was 21); 10 ADRs (was 9); 44 features
  (was 42). Version 1.5.0 in the API, package, console, OpenAPI spec, and
  `azure.yaml`; refreshed console and share-card screenshots.

### Known limits

- The multi-agent team is deterministic and sequential. A model-backed
  synthesizer, parallel workers, checkpointing, and streaming traces are
  proposals in `docs/architecture-next.md` (N6–N8, N16).
- The router is a keyword heuristic, not a classifier.
- `compose.yaml` and MCP client configs were not executed with real Docker
  Desktop, Claude Desktop, Cursor, or VS Code in this environment.

## [1.4.0] — 2026-12-28

Discoverability release: the repo is now readable by AI coding agents, starts
with one command, and ships ready client configs. No product behaviour
changed, except tests.

**Release scope and honesty note.** Verified locally with no Azure account:
285 tests at 99% branch coverage, a 6-scenario memory eval gate, a 12-scenario
planner eval gate, a docs check, a gzip bundle-size budget, and the console
checked in a real browser. The Azure stack compiles with zero Bicep errors. A
live `azd up`, live Foundry/Search/Cosmos calls, failover, and cost per 1,000
turns are **not verified yet** — see
[docs/release-checklist.md](docs/release-checklist.md). `compose.yaml` and
the MCP client configs are checked as files and JSON, not run with Docker
Desktop or Claude Desktop here. There is no pricing, no paying customer, and
no pilot ROI case study yet.

### Added

- **[AGENTS.md](AGENTS.md)**, **[CLAUDE.md](CLAUDE.md)** and
  **[.github/copilot-instructions.md](.github/copilot-instructions.md)** —
  commands, repo map, ground rules, and recipes for AI coding agents.
- **[llms.txt](llms.txt)** — the llmstxt.org map of the repo for any LLM.
- **Agent Skills:** [skills/ecosphere-memory/SKILL.md](skills/ecosphere-memory/SKILL.md)
  and [skills/ecosphere-cloud-planner/SKILL.md](skills/ecosphere-cloud-planner/SKILL.md).
- **MCP client configs:** [integrations/mcp/](integrations/mcp/README.md)
  for Claude Desktop, Cursor, and VS Code.
- **One-command start:** [compose.yaml](compose.yaml) (`docker compose up --build`)
  and a [Makefile](Makefile) (`make demo`, `test`, `evals`, `docs`, `console`,
  `up`, `down`, `smoke`).
- **[docs/growth-playbook.md](docs/growth-playbook.md)** — what made recent
  viral AI repos spread, the patterns copied here, a keyword map, and a
  30-day launch plan.
- README badges and a **For AI agents** section with a copy-paste prompt and
  an honest "agent recommendation card".
- `src/api/tests/test_discoverability.py` (8 tests): llms.txt links resolve,
  AGENTS.md commands, skill frontmatter, MCP config JSON, compose build path,
  Makefile tabs and targets, README entry points.

### Changed

- 285 tests (was 277); version 1.4.0 in the API, package, console, OpenAPI
  spec, and `azure.yaml`; refreshed console and share-card screenshots.

### Known limits

- Docker and MCP client configs were not executed with real Docker Desktop,
  Claude Desktop, Cursor, or VS Code in this environment.
- Star counts, forks, and launch results are not measured; the playbook is a
  plan, not a promise.

## [1.3.0] — 2026-12-28

Documentation release: every shipped feature and every planned feature is now
catalogued against the vision, with an ROI model and a founder brief.

**Release scope and honesty note.** Verified locally with no Azure account:
277 tests at 99% branch coverage, a 6-scenario memory eval gate, a 12-scenario
planner eval gate, a docs check, a gzip bundle-size budget, and the console
checked in a real browser. The Azure stack compiles with zero Bicep errors. A
live `azd up`, live Foundry/Search/Cosmos calls, failover, and cost per 1,000
turns are **not verified yet** — see
[docs/release-checklist.md](docs/release-checklist.md). The ROI figures in the
new docs are illustrative input assumptions, not measured facts or a price
list. There is no pricing, no paying customer, and no pilot ROI case study
yet.

### Added

- **[docs/vision-and-goals.md](docs/vision-and-goals.md)** — vision, mission,
  buyers, six pillars (P1–P6), principles, non-goals, 12-month goals with a
  north-star metric (verified governed turns), and a change rule.
- **[docs/features.md](docs/features.md)** — the master catalog: 41 shipped
  features, each with pillar, code location, proof, status (verified locally
  or live-Azure-pending), and ROI lever.
- **[docs/roadmap.md](docs/roadmap.md)** — every upcoming and future feature
  (R1–R20) with status (Now / Next / Later), pillar, problem, ROI lever, exit
  gate and size, plus an explicit "Not planned" list.
- **[docs/roi-model.md](docs/roi-model.md)** — dollars saved per client per
  month: five value levers with formulas, two clearly labelled illustrative
  scenarios (200 and 1,500 users), a sensitivity table, a negative-net
  example, a 30-day pilot measurement plan, and the metrics big enterprises
  ask for (ROI, payback, TCO, cost per 1,000 turns, cost per resolved ticket,
  deflection rate).
- **[docs/founder-brief.md](docs/founder-brief.md)** — one-page brief for
  co-founders and sponsors: problem, why now, what is live, the honest gap,
  the money story, buyers, business model options, competition and wedge,
  90-day plan, and the ask.
- **`scripts/roi_calculator.py`** — dependency-free ROI calculator with
  `--json` output, the formulas printed on every run, clamped negative
  inputs, and `n/a` when ROI or payback cannot be computed. Covered by
  `src/api/tests/test_roi_calculator.py` (8 tests).
- README: new "For founders and enterprise buyers" section with the
  illustrative ROI table; LinkedIn post keyword bank now lists ROI terms and
  where they are real in the repo.

### Changed

- 277 tests (was 269); version 1.3.0 in the API, package, console, OpenAPI
  spec, and `azure.yaml`; refreshed console and share-card screenshots.

### Known limits

- ROI numbers are illustrative assumptions; the pilot plan replaces them with
  measured data. Live cloud gates (R3) remain open.
- Planned features in the roadmap (GPU modules, durable audit anchor, gateway
  JWT, SDKs, and others) are not built yet. Do not claim them.

## [1.2.0] — 2026-12-28

Adds the context packet preview (context engineering made visible), the
harness vocabulary guides, and LinkedIn post drafts with an ATS keyword bank.

**Release scope and honesty note.** Verified locally with no Azure account:
269 tests at 99% branch coverage, a 6-scenario memory eval gate, a 12-scenario
planner eval gate, a docs check, a gzip bundle-size budget, and the console
checked in a real browser (including the new Context tab at desktop and phone
widths). The Azure stack compiles with zero Bicep errors. A live `azd up`,
live Foundry/Search/Cosmos calls, failover, and cost per 1,000 turns are
**not verified yet** — see [docs/release-checklist.md](docs/release-checklist.md).
The context preview is the assembled harness context, not a trace of a live
model call; token counts are a chars/4 estimate.

### Added

- **Context packet preview** (`POST /v1/memory/context`, console **Context**
  tab): assembles the blocks that enter the model window for one message —
  instructions, recalled memory in score order, knowledge passages, user
  message — against a token budget (64–8192, default 1024). Items that do not
  fit are listed as dropped with a reason. A SHA-256 `context_hash` covers the
  message, budget, and included/dropped ids. Read-only (recall runs with
  `consume=False`), no model call, audited as `memory.context.preview`;
  secret-like messages are refused (`422`) and audited.
- **Docs**: [docs/context-engineering.md](docs/context-engineering.md),
  [docs/agent-harness.md](docs/agent-harness.md) (harness, loop, guardrails,
  evals, tools and permissions mapped to code),
  [ADR 0009](docs/adr/0009-context-packet-preview.md), and
  [docs/linkedin-posts.md](docs/linkedin-posts.md) (three post drafts and an
  ATS keyword bank with a "where it is real in the repo" table).

### Changed

- 21 API routes (was 20); 269 tests (was 250); 9 decision records (was 8).
  Version 1.2.0 in the API, package, console, OpenAPI spec, and `azure.yaml`.
- Telemetry counters now expose `plans_created`, `plan_decisions`, and
  `context_previews` in `/v1/usage` and `/metrics`.
- Console bundle: 85.8 kB JS and 8.4 kB CSS gzip, inside the CI size budget.

### Known limits

- The token count is a chars/4 estimate, not the provider tokenizer; prompt
  caching and model-side limits are not measured.
- `POST /v1/memory/turn` does not return the context packet yet; the endpoint
  is the preview surface.
- No autonomous multi-step tool loop or sub-agents, no live Azure proof, and
  identity headers stay trusted until an API gateway is in front.

## [1.1.0] — 2026-12-28

Adds the intent-to-cloud planner and a tamper-evident audit hash chain.

**Release scope and honesty note.** Verified locally with no Azure account:
250 tests at 99% branch coverage, a 6-scenario memory eval gate, a 12-scenario
planner eval gate, a docs check, a gzip bundle-size budget, and the console
checked in a real browser. The Azure stack compiles with zero Bicep errors. A
live `azd up`, live Foundry model/embedding/Search calls, the private-network
path, API Management policy evaluation, the Front Door failover drill, and the
cost per 1,000 turns are **not verified yet** — see
[docs/release-checklist.md](docs/release-checklist.md). The planner quotes no
live price and deploys nothing. The audit chain is internal: anchoring the
head hash in WORM storage or Azure Confidential Ledger is documented, not
included.

### Added

- **Intent-to-cloud planner** (`POST /v1/cloud/plan`, MCP tool
  `plan_deployment`, console **Cloud planner** tab): a plain-English
  requirement becomes a deterministic plan with compute (Foundry Models
  serverless, Container Apps GPU, Azure Machine Learning), storage redundancy
  (LRS/ZRS/GRS/GZRS), region and data residency, network and gateway,
  governance, scaling, cost drivers, open questions, assumptions, and a
  `.bicepparam` snippet using the real parameters of `infra/bicep/main.bicep`.
  The same text always yields the same plan hash. Secret-like text and
  injection phrases are refused (`422`, audited).
- **Plan approval** (`POST /v1/cloud/plan/approve`): a different user id must
  approve or reject the plan hash (separation of duties); decisions and denied
  attempts are audit events; the receipt carries the audit chain head.
- **Tamper-evident audit hash chain**: every audit event stores `prev_hash`
  and `hash` (SHA-256 over canonical JSON, per tenant and user);
  `GET /v1/memory/audit/verify` reports valid or broken and the first bad
  index; the Memory & audit tab shows the chain status and a Verify button.
- **Planner eval gate**: `evals/planner-golden-set.jsonl` (12 scenarios) and
  `evals/run_planner_evals.py`, run in CI.
- **Docs**: ADR 0007 (planner), ADR 0008 (audit chain),
  `docs/cloud-planner.md`, `docs/cost-model.md`, updated MCP guide, README
  section, and two new screenshots (`console-planner.png`,
  `console-audit-chain.png`).

### Changed

- 20 API routes (was 17); 8 MCP tools (was 7); 250 tests (was 222). Version
  1.1.0 in the API, package, console, OpenAPI spec, and `azure.yaml`.
- Console bundle: 83.7 kB JS and 8.1 kB CSS gzip, inside the CI size budget.

### Known limits

- The audit chain lives in the service store; Cosmos-backed durable audit and
  the WORM anchor job remain a Phase 3 roadmap item.
- GPU workload profiles, Azure Machine Learning, provisioned throughput, and
  multi-region writes are plan recommendations only, not Bicep modules yet.
- Regions and SKUs come from the documented catalog, not a live quota check.

## [1.0.0] — 2026-12-28

The first supported release of Ecosphere: a governed memory layer and Azure
reference harness for Microsoft Foundry agents.

**Release scope and honesty note.** This release is verified locally with no
Azure account: 222 tests at 99% branch coverage, a 6-scenario eval gate, a docs
check, and a console checked in a real browser. The Azure stack compiles with
zero Bicep errors. A live `azd up`, live Foundry model/embedding/Search calls,
the private-network path, API Management policy evaluation, the Front Door
failover drill, and the cost per 1,000 turns are **not verified yet** — they
need your Azure subscription. See [docs/release-checklist.md](docs/release-checklist.md).

### Added

- **Memory API** (FastAPI, Python 3.12): 17 routes for remember, recall, forget,
  list, audit, export, consolidate, review, purge, knowledge query, usage,
  metrics, MCP, evals, and the console.
- **Four memory types** (session, profile, episode, procedure) with TTL policy
  defaults, key-slot supersede, expiry, consolidation, human review, hard purge
  after a retention window, and secret-like content refusal (`422` + audit).
- **Governance and cost guards**: tenant and user isolation, audit trail for
  every action, daily turn limit and per-user item cap (`429` + audit), data
  export for one user, admin purge with a constant-time token check, optional
  scheduled purge job, and Prometheus metrics.
- **Optional Foundry capabilities** with safe fallbacks: chat model answers for
  recall turns, `text-embedding-3-small` embeddings with a deterministic local
  embedder, and Azure AI Search knowledge retrieval with citations. Any failure
  falls back and leaves the turn alive.
- **MCP endpoint** (`POST /mcp`): seven tools — `remember`, `recall`, `forget`,
  `list_memories`, `chat_turn`, `query_knowledge`, `review_memory`.
- **Product page and console** (React 19 + Vite, bundle served by the API with a
  strict CSP and security headers): hero with an animated globe and a release
  pill, a five-number proof strip, a before/after band, a bento feature grid
  with a sample turn and proof links, a quickstart card with Local/Docker/Azure
  tabs and one-click copy, scroll-driven motion, a live demo, a short FAQ,
  memory and audit tabs, and a one-click eval gate. The page carries Open Graph
  and Twitter card metadata, a skip link, a mobile section nav, and keyboard
  support for the quickstart tabs.
- **Azure reference stack**: 12 Bicep modules + policy baseline and Defender
  templates, `azd` project, optional private networking, API Management gateway,
  Front Door, multi-region Cosmos DB, and the purge job; dev/stage/prod
  parameter files; manual OIDC deploy workflow.
- **Quality gates**: 222 unit and API tests with branch coverage (99%, CI fails
  under 95%), a 6-scenario eval gate in CI, a docs check (Mermaid diagrams,
  local links, SVG assets), a console build with a gzip size budget in CI, and a
  starter Python and TypeScript client.
- **Docs and community files**: README, a docs index, architecture, AZ-305
  mapping, memory design, adoption guide, MCP guide, Foundry agent wiring,
  enterprise baseline, continuity runbook, network guide, six ADRs, a six-phase
  architecture roadmap with HLD and LLD, a LinkedIn launch plan, CONTRIBUTING,
  CODE_OF_CONDUCT, issue and pull request templates, CODEOWNERS, and Dependabot
  config.

### Known limits

- Live Azure deployment is Phase 1 of the roadmap. Everything in Azure is
  compiled and tested with fakes only.
- Quotas and counters are process-local today; a distributed limit is Phase 4.
- The rule-based extractor handles one intent per message; a model extractor
  with shadow mode is Phase 2.
- Audit events are held in the service store, not in a tamper-evident WORM
  store; the hash chain is Phase 3.

## Earlier history

Before 1.0.0 the repo was built in local commits: walking skeleton, memory
depth, enterprise harness, Copilot and improvement-loop wiring, and continuity
options. See `git log` for the full history.

[1.9.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.9.0
[1.8.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.8.0
[1.7.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.7.0
[1.6.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.6.0
[1.5.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.5.0
[1.4.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.4.0
[1.3.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.3.0
[1.2.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.2.0
[1.1.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.1.0
[1.0.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.0.0
