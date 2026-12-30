# Roadmap — upcoming and future features, aligned to the pillars

Every item has an ID (R1, R2, ...), a pillar from
[vision-and-goals.md](vision-and-goals.md), a status, and an exit gate that
can be checked. Shipped features are in [features.md](features.md). Phase-wise
architecture design for the larger platform work lives in
[architecture-roadmap.md](architecture-roadmap.md); this page is the single
list of what comes next. The 60-item multi-agent-first expansion lives in
[architecture-next.md](architecture-next.md) (N1–N10 shipped in v1.6.0).

Status: **Now** = next release cycle; **Next** = within two cycles;
**Later** = designed, no date; **Not planned** = explicitly out of scope.

## Now

| ID | Feature | Pillar | Problem it solves | What ships | ROI lever | Exit gate | Size |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | Turn returns the context packet | P2 | The context preview and the live turn are two surfaces; a user must re-ask to see what a turn used | `POST /v1/memory/turn` accepts `include_context: true` and returns the same packet shape plus a link to the audit event | Smaller prompts, visible drops, faster debugging | Packet in the turn response matches `POST /v1/memory/context` for the same memory; tests and console trace update | S |
| R2 | API gateway JWT validation by default | P3 | The API trusts `X-Ecosphere-Tenant` and `X-Ecosphere-User` headers until a gateway is in front | APIM policy validates an Entra token, maps claims to tenant/user headers, strips client-supplied headers; local mode unchanged | Faster security review; stops identity spoofing | An unsigned or wrong-audience request gets `401` at the gateway; test policy XML and a live check | M |
| R3 | Live Azure verification and cost measurement | P1, P5, P6 | `azd up`, Foundry, Search, Cosmos vector search, failover, and cost per 1,000 turns are unverified | A recorded run of docs/release-checklist.md cloud gates with date, region, inputs, and cost | The first real number for cost per 1,000 turns and payback | Checklist rows filled with dates; cost per 1,000 turns written in docs/cost-model.md | M |
| R4 | Real tokenizer for the context budget | P2 | Context budget uses a chars/4 estimate | Token counting with the provider tokenizer when available, estimate as fallback, same response field plus `tokenizer` name | Prevents over-budget prompts and retries | Packet shows the tokenizer used; estimate remains the fallback in local mode | S |
| R5 | Durable audit anchor (WORM or Confidential Ledger) | P5 | The hash chain proves internal consistency, not against a full rewrite or store deletion | Nightly job writes the chain head to a locked WORM blob container, or to Azure Confidential Ledger behind a flag; `audit/verify` reports the last anchor and whether the head still matches | Audit evidence for regulated buyers | Tamper test: rewrite the store, verify fails against the anchor; docs updated | M |
| R6 | Cosmos-backed durable audit | P5 | The audit chain is in the service store and resets with the process in local mode | Audit events persisted per tenant with the same hash chain, verify reads from Cosmos | Survives restarts and scales across replicas | Restart test keeps the chain valid; concurrent write test keeps one chain per scope | M |
| R7 | Supply-chain hardening | all | Actions are not SHA-pinned; Python dependencies are not locked against a compromised release | Pin every GitHub Action to a commit SHA, lock Python dependencies, add a dependency-review check | Avoids a tj-actions or Shai-Hulud style incident | CI passes with SHA pins; lockfile reviewed by Dependabot | S |

## Next

| ID | Feature | Pillar | Problem it solves | What ships | ROI lever | Exit gate | Size |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R8 | GPU and Azure ML Bicep modules | P6 | The planner recommends Container Apps GPU and Azure Machine Learning, but the modules do not exist | Optional modules and parameter flags: serverless GPU profile, Azure ML compute for training, provisioned throughput | Right-sized AI compute instead of idle GPU | Bicep compiles; plan output stops saying "not in templates"; live check in R3 | L |
| R9 | Front Door failover drill | P5, P6 | Secondary Region, Front Door, and second API hostname exist in Bicep but are untested | Tested runbook: fail over, verify health, fail back, record RTO/RPO | Quantified downtime risk reduction | Drill log with timestamps in docs/continuity.md | M |
| R10 | Model-graded rubric evals | P4 | The golden sets check outcomes and rules, not open-ended answer quality | Rubric scenarios with a judge model, pass threshold per scenario, a third CI gate that stays optional offline | Measurable answer quality across model changes | Gate fails on a seeded bad answer; local mode skips it with a clear message | M |
| R11 | SDKs for Python and TypeScript | P1 | Teams copy HTTP calls; samples are not packages | Typed clients with retry, paging, and the two headers; published as `ecosphere` packages | Faster integration; less glue code | Package install test; client contract test against the API | M |
| R12 | Policy packs and data-residency profiles | P3, P5 | Teams write retention and compliance rules themselves | Versioned policy packs (for example support, HR, finance) with TTL, review rules, redaction classes, and residency defaults | Audit prep time; fewer misconfigurations | Pack tests; planner uses the pack; docs for each pack | M |
| R13 | Knowledge ingestion connector | P2, P4 | Knowledge search needs a ready index | Blob or SharePoint connector that chunks, embeds, and indexes documents with permission tags; eval scenarios for citation accuracy | Grounded answers over company data | Ingestion test with a sample folder; citation eval passes | L |

## Later

| ID | Feature | Pillar | Problem it solves | What ships | ROI lever | Exit gate |
| --- | --- | --- | --- | --- | --- | --- |
| R14 | Multi-step tool loop with step limits | P2 | The turn calls a model once; real agents need several tool calls | Bounded loop: max steps, budget per run, error policy, pause for human approval on write tools, full trace | Automates multi-step work without runaway cost | Step-limit and budget tests; injection scenario still refused |
| R20 | Pitch surface and frontend test suite |
| R21 | Architecture review swarm and design-doc pack | P4, P2 | Design docs were one short page, and architecture gaps lived only in prose | **Shipped in v1.9.0:** 60 architecture agents across 12 disciplines, 30 demands A01–A30 (20 shipped docs/code, 10 proposed), API, Architecture console tab, HLD, LLD, and agent concepts map ([architecture-swarm.md](architecture-swarm.md), ADR 0014) | A founder or contributor gets a ranked architecture backlog and call-level diagrams from one place | Swarm tests, docs check, frontend tests, and browser check pass |
 P4, P2 | The console had browser spot checks only, and the site lacked pricing, buyers, and a student fork path | **Shipped in v1.8.0:** Vitest + Testing Library suite (49 tests, 70% coverage gate) in CI, plus landing sections for pitch, customers, proposed pricing, agent loop, and students/ATS ([pitch-and-pricing.md](pitch-and-pricing.md), ADR 0013). Live price validation with paying pilots is still open | A founder can pitch from the site and a contributor can trust the UI with tests | Frontend tests pass in CI; pricing section states it is unvalidated |
| R15 | Sub-agents and handoff | P2 | Long tasks need specialisation and state between steps | **Partial in v1.6.0:** bounded six-agent team with recorded handoffs, optional model synthesizer, parallel context/planner fan-out, one depth-1 helper, and per-agent tool allow-lists (docs/multi-agent.md; architecture-next N6, N7, N9, N10). Full handoff eval set, retry, and streaming traces still open (N13–N16) | Better completion on long tasks | Handoff eval shows no lost context |
| R16 | Durable long-running agents | P2, P5 | Jobs that outlast a session need saved state | **Partial in v1.6.0:** per-hop local checkpoints (memory or file) and resume with the same handoffs (architecture-next N8). A distributed durable workflow store, retry policy, and audit per step are still open | Fewer restarts and manual follow-ups | Crash-and-resume test passes |
| R17 | Multi-region writes for Cosmos DB | P6 | Active-active needs conflict handling | Conflict policy, planner option, chaos test | Higher availability | Conflict test; planner marks the trade-off |
| R18 | Savings dashboard | P6 | ROI inputs are collected by hand | A view that reads `/v1/usage`, tokens, and cost inputs to show cost per 1,000 turns and trend | Live ROI for the buyer | Numbers match the calculator and invoices |
| R19 | Managed control plane (hosted option) | P6 | Some teams want no operations | Multi-tenant hosted API with the same container, per-tenant audit anchor, billing by metered turns | New revenue line | Tenant isolation and billing tests |
| R20 | Azure Marketplace listing and private offer | P6 | Enterprise procurement prefers marketplace | Listing with private-plan pricing and terms | Faster procurement | Listed; purchase test in a sandbox subscription |
| R22 | Agent interoperability and operations pack | P2, P4, P5 | External agents need A2A, operators need SSE traces, idempotent retries, signed webhooks, per-agent identity, and OTel export | **Shipped in v2.0.0 (local):** SSE stream, Idempotency-Key replay guard, signed webhooks, local agent identity tokens, A2A-shaped endpoint and card, OTLP GenAI JSON export, and the Agent ops console tab ([agent-interop-and-ops.md](agent-interop-and-ops.md), ADR 0015) | A caller can stream, retry safely, verify webhooks, identify agents, and export standard traces | Local tests, frontend tests, docs check, and browser check pass. Live Entra Agent ID, external A2A conformance, real webhook receivers, and a live collector are not verified |

## Not planned

| Item | Why not |
| --- | --- |
| Public blockchain writes or tokens | Proves existence, not correctness; slow, costly, leaks metadata. Roadmap R5 uses WORM storage or Confidential Ledger |
| Autonomous deployment without human approval | The product plans; a human reviews; a second human approves; a person runs `azd` |
| Storing customer secrets or credentials | Refused by design; managed identity and Key Vault hold access |
| Training models on customer data | Data stays in the customer tenant under their retention rules |
| A general agent framework or foundation model | Ecosphere is the governed memory, context, and trust layer around Foundry agents |

## How to change this roadmap

1. Add or edit a row with a stable ID, pillar, ROI lever, and exit gate.
2. When an item ships, move it to [features.md](features.md) with its proof
   and add a CHANGELOG entry.
3. If an item is dropped, move it to "Not planned" with the reason. Do not
   delete the history.
