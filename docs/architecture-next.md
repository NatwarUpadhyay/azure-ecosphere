# Next architecture — 60 changes, multi-agent first

This is the 60-item expansion of [roadmap.md](roadmap.md). It lists the next
architectural changes in order of leverage, with the pillar, size, and an exit
gate that can be checked. Items N1–N10 shipped in v1.6.0 (N1–N5 in v1.5.0).
Everything else is a proposal: no date, no promise. When an item ships, it moves
to [features.md](features.md) with its proof.

Sizes: **S** = days, **M** = one to two weeks, **L** = a month or more.
Pillars: P1 grounded memory, P2 context engineering and harness, P3 guardrails
and human-in-the-loop, P4 proof by evals, P5 tamper-evident audit and
enterprise controls, P6 Azure-native plan-first ops.

## A. Multi-agent runtime (the core of v1.5 and after)

| ID | Change | Pillar | Size | Exit gate | Status |
| --- | --- | --- | --- | --- | --- |
| N1 | Deterministic six-agent orchestrator with explicit handoffs and a hop limit | P2, P3 | M | Trace has one step per agent, hops ≤ 5, `agents.run` audit event | ✅ v1.5.0 |
| N2 | Agent roster and run endpoints (`GET /v1/agents/team`, `POST /v1/agents/run`) | P2 | S | API tests for roster, routes, handoffs | ✅ v1.5.0 |
| N3 | Agent Team console tab with replay of the trace and handoff lines | P2 | S | Tab sends a real request, shows all six agents, plan, context, and chain state | ✅ v1.5.0 |
| N4 | State-preserving console tabs (visited panels stay mounted, hidden) | P2 | S | Switching tabs keeps local state and makes no extra fetch | ✅ v1.5.0 |
| N5 | Multi-agent tests: routes, hop budget, isolation, injection, secrets, audit | P4 | S | 15 tests pass; coverage stays ≥ 95% | ✅ v1.5.0 |
| N6 | Model-backed synthesizer agent (optional, falls back to deterministic) | P2, P4 | M | With a model configured, the answer is model-written and marked `answer_source: model`; without it, identical local output; failure falls back and marks the step `warn` | ✅ v1.6.0 |
| N7 | Parallel fan-out for independent workers (context + planner at the same time) | P2 | M | Wall time for a plan run drops; trace still shows both steps; hop count unchanged | ✅ v1.6.0 |
| N8 | Run checkpoints: save each hop, resume after a crash | P2, P5 | L | Kill-and-resume test finishes the run and replays the same handoff summaries | ✅ v1.6.0 |
| N9 | Sub-agent recursion with a depth limit (worker spawns one helper) | P2 | M | Depth 1 only; a recursive request is refused with a clear detail; hop budget still holds | ✅ v1.6.0 |
| N10 | Per-agent scoped credentials and tool allow-lists | P3 | M | A worker cannot call a tool outside its allow-list; test proves a denied call | ✅ v1.6.0 |
| N11 | Agent registry in config (YAML) with versioned rosters | P2, P6 | S | Roster loads from config, version is in the trace and `/v1/agents/team` | proposed |
| N12 | Human approval step inside the team (pause for a second user on write tools) | P3 | M | A plan run returns `awaiting_approval`; approval resumes with a recorded receipt | proposed |
| N13 | Multi-agent MCP tool (`run_agent_team`) alongside the eight tools | P2 | S | MCP tool list shows nine tools; one call returns the trace | proposed |
| N14 | Agent handoff evaluation set (does a plan request always route to the planner?) | P4 | S | Golden set of 20 routing cases; 100% expected routes; runs in CI | proposed |
| N15 | Dead-letter and bounded retry per agent (one retry, then `warn`) | P2, P5 | S | A failing knowledge agent is retried once, then the run continues; trace marks both attempts | proposed |
| N16 | Streaming run trace (Server-Sent Events, one event per hop) | P2 | M | Console shows steps as they happen; the final event equals the non-streaming body | proposed |
| N17 | Cross-tenant shared knowledge agent with citation permission tags | P2, P5 | L | A user sees only passages they are allowed to read; test proves the filter | proposed |

## B. Memory and context

| ID | Change | Pillar | Size | Exit gate | Status |
| --- | --- | --- | --- | --- | --- |
| N18 | Turn returns the context packet (`include_context: true`, roadmap R1) | P2 | S | Packet in the turn equals `POST /v1/memory/context` for the same memory | proposed |
| N19 | Real tokenizer with estimate fallback (roadmap R4) | P2 | S | Packet reports the tokenizer name; local mode keeps chars/4 | proposed |
| N20 | Semantic dedupe on write (merge near-duplicates, keep one) | P1 | M | Two phrasings of one fact collide above a threshold; audit shows the merge | proposed |
| N21 | Memory importance score tuned from eval failures | P1, P4 | S | Eval shows recall accuracy ≥ 0.9 on the expanded set | proposed |
| N22 | Contradiction detector (old fact conflicts with new one, even without a key) | P1 | M | Eval scenario: a conflicting fact is flagged or superseded; no stale answer | proposed |
| N23 | Episodic summaries of a session instead of raw turns | P1, P2 | M | Session end writes one summary item; turn count and tokens drop, eval stays green | proposed |
| N24 | Per-memory provenance (which turn, which agent, which source) | P5 | S | Every item shows its source turn id and agent; export includes it | proposed |
| N25 | Memory portability format (JSON export/import with a schema version) | P1, P5 | S | Export → import into a fresh tenant keeps ids, keys, and audit links | proposed |
| N26 | Retention policy packs (support, HR, finance profiles, roadmap R12) | P3, P5 | M | Pack tests pass; planner uses the pack defaults | proposed |
| N27 | Prompt-cache-friendly context layout (stable prefix first) | P2, P6 | M | Packet marks the stable prefix; a test shows the same hash prefix across turns | proposed |

## C. API and protocol

| ID | Change | Pillar | Size | Exit gate | Status |
| --- | --- | --- | --- | --- | --- |
| N28 | API versioning in the path (`/v2/...` preview) with deprecation headers | P2, P6 | M | Old paths keep working with a `Sunset` header; contract tests cover both | proposed |
| N29 | Idempotency keys for remember, forget, plan, and agent runs | P5 | M | A repeated POST with the same key returns the first result; no duplicate audit rows | proposed |
| N30 | Rate limiting per tenant and user (token bucket, 429 with `Retry-After`) | P3 | M | Load test hits the limit, gets 429, recovers after the window | proposed |
| N31 | ETag and conditional GET for items and audit lists | P2 | S | Unchanged data returns 304; tests cover both paths | proposed |
| N32 | Cursor pagination on audit, items, and export | P2, P6 | M | 500 events page through with no gaps or repeats | proposed |
| N33 | Webhooks for audit events (memory forgotten, plan approved, run finished) | P2, P5 | M | Signed webhook with retry and dead letter; test verifies the signature | proposed |
| N34 | OpenAPI drift gate (generated schema compared in CI) | P4 | S | CI fails when a route changes without a spec update | proposed |
| N35 | Typed Python and TypeScript SDKs (roadmap R11) | P1 | M | Install test and contract test against the API | proposed |
| N36 | GraphQL read view for items, audit, and usage (optional) | P2 | L | Queries return the same numbers as REST; cost guard documented | proposed |

## D. Azure infrastructure and operations

| ID | Change | Pillar | Size | Exit gate | Status |
| --- | --- | --- | --- | --- | --- |
| N37 | Live Azure verification run with dated checklist rows (roadmap R3) | P1, P5, P6 | M | `azd up` succeeds in one subscription; cost per 1,000 turns recorded | proposed |
| N38 | APIM JWT validation policy on by default (roadmap R2) | P3 | M | Unsigned or wrong-audience request gets 401 at the gateway | proposed |
| N39 | Durable audit anchor in WORM blob or Confidential Ledger (roadmap R5) | P5 | M | Tamper test: rewritten store fails verify against the anchor | proposed |
| N40 | Cosmos-backed durable audit with one chain per scope (roadmap R6) | P5 | M | Restart test keeps the chain valid | proposed |
| N41 | Container Apps worker pool for long planner or ingestion jobs | P6 | M | A 10-minute job completes; API latency is unaffected | proposed |
| N42 | GPU and Azure ML Bicep modules (roadmap R8) | P6 | L | Bicep compiles; plans stop saying "not in templates" | proposed |
| N43 | Front Door failover drill with recorded RTO and RPO (roadmap R9) | P5, P6 | M | Drill log with timestamps in `docs/continuity.md` | proposed |
| N44 | Multi-region writes for Cosmos DB with a conflict policy (roadmap R17) | P6 | L | Conflict test; planner marks the trade-off | proposed |
| N45 | Supply-chain hardening: SHA-pinned Actions, locked Python deps (roadmap R7) | all | S | CI passes with pins; Dependabot reviews | proposed |
| N46 | Blue/green Container Apps revision swap with automatic rollback | P5, P6 | M | A bad revision rolls back on health failure; drill log recorded | proposed |
| N47 | Cost guardrails in Bicep (budget alerts, max replicas, serverless Cosmos caps) | P6 | S | Budget alert fires in a test subscription; caps match the plan | proposed |

## E. Console, look, and snappy feel

| ID | Change | Pillar | Size | Exit gate | Status |
| --- | --- | --- | --- | --- | --- |
| N48 | Hero quickstart button copies the command and confirms in place | P2 | S | Click copies the command; label changes to "Copied" | ✅ v1.5.0 |
| N49 | Prefetch on tab hover/focus and optimistic skeleton states | P2 | S | Hovering a tab starts its data load; no empty flash on click | proposed |
| N50 | Keyboard command palette (Ctrl/Cmd+K: run demo, switch tab, run team) | P2 | M | Palette opens with the keyboard, lists actions, and runs them | proposed |
| N51 | View Transitions between tabs with reduced-motion fallback | P2 | S | Tabs cross-fade in modern browsers; motion is off when the user asks | proposed |
| N52 | Response-time budget on the console (UI actions under 100 ms) | P2, P4 | S | CI measure: tab switch < 50 ms, first paint < 1 s on a cold load | proposed |
| N53 | Shareable run links (encode a run id in the URL, load the trace read-only) | P2 | M | Opening the link shows the same trace without re-running | proposed |
| N54 | Mobile-first agent team layout and touch targets | P2 | S | Phone width 360 px shows no horizontal overflow; buttons ≥ 44 px | proposed |
| N55 | Savings dashboard reading `/v1/usage` and cost inputs (roadmap R18) | P6 | M | Numbers match the ROI calculator and invoices | proposed |
| N56 | Accessibility pass: live regions for every async result, focus order, contrast | P2 | S | Automated axe check and a keyboard-only walkthrough pass | proposed |

## F. Trust, security, and proof

| ID | Change | Pillar | Size | Exit gate | Status |
| --- | --- | --- | --- | --- | --- |
| N57 | Data residency guard (refuse a plan whose region leaves the named area) | P3, P5 | S | Test: EU request with a US region is refused or corrected | proposed |
| N58 | Redaction classes (email, phone, card-like numbers) with a policy flag | P3, P5 | M | Residency/redaction tests; audit records the class, not the value | proposed |
| N59 | Model-graded rubric evals as an optional third CI gate (roadmap R10) | P4 | M | Gate fails on a seeded bad answer; local mode skips with a clear message | proposed |
| N60 | Signed releases (SLSA provenance, checksums) and a published SBOM | P5 | M | Release page shows provenance and checksums; verify script passes | proposed |

## How to use this list

1. Pick the top item that matches the pillar you are working on.
2. Write the test or exit-gate check first, then ship the smallest change.
3. Move the item to [features.md](features.md) with its proof and add a
   CHANGELOG entry.
4. Update this table's status column. Do not delete rows; mark them dropped
   with a reason in [roadmap.md](roadmap.md)'s "Not planned" table.
