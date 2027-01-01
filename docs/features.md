# Feature catalog — every shipped capability with its proof

This is the master list of shipped features at v2.0.0. Each row names the
pillar it serves ([vision-and-goals.md](vision-and-goals.md)), where the code
lives, how it is proven, and what it saves or protects. Planned features are
in [roadmap.md](roadmap.md).

Status legend (same as architecture-roadmap.md):

| Label | Meaning |
| --- | --- |
| ✅ | In the repo and verified locally: tests, eval gate, browser, or Bicep compile |
| 🟡 | In the repo and unit-tested with fakes, but not verified against a live Azure subscription |
| ⬜ | Not built yet; see roadmap |

## Core memory (P1)

| ID | Feature | What it does | Status | Proof | ROI lever |
| --- | --- | --- | --- | --- | --- |
| F1 | Typed memory lifecycle | Four types (profile, procedure, episode, session) with TTL defaults: 180d, none, 30d, 1d | ✅ | `app/service.py`, `tests/test_service.py` | Fewer repeated questions; smaller prompts |
| F2 | Supersede on slot | A new item with the same type and key replaces the old value; recall returns the new one | ✅ | `tests/test_service.py`, eval `supersede_stale_value` | Stops stale answers; avoids wrong actions |
| F3 | Selective forget and forget-all | Remove by ids, key, or everything; audited | ✅ | `tests/test_service.py`, eval `selective_forgetting` | Data-rights requests without a rebuild |
| F4 | Expiry, retention, consolidation, review queue | Policy TTL, sweep, merge, human approve/reject of a memory item | ✅ | `tests/`, `app/policies.py` | Controls storage growth and stale context |
| F5 | Data export | Every item and audit event for one user in one call | ✅ | `GET /v1/memory/export`, tests | GDPR access requests in one call |
| F6 | Tenant and user isolation | Every query is scoped by tenant and user from headers | ✅ | `tests/`, isolation cases | Blocks cross-customer leaks |
| F7 | Rule-based memory extractor | Finds remember, procedure, and forget intents without a model | ✅ | `app/extraction.py`, tests | Zero-model cost and deterministic behaviour |
| F8 | Optional Foundry model answers | Model writes recall answers; falls back to the deterministic reply on failure | 🟡 | `app/answer.py`, tests with fakes | Better answers when you want them, no outage when the model fails |
| F9 | Embeddings with fallback | Local deterministic vectors, or Foundry `text-embedding-3-small` | 🟡 | `app/embeddings.py`, tests | Semantic recall; no hard dependency |
| F10 | Knowledge retrieval with citations | Azure AI Search passages with titles and scores | 🟡 | `app/knowledge.py`, tests | Grounded answers from company documents |
| F11 | Cosmos DB store adapter | Same store contract on Cosmos DB with vector policy | 🟡 | `app/store_cosmos.py`, tests | Managed, scalable store in your tenant |
| F12 | Admin purge | Hard-deletes inactive items past retention; admin token protected | ✅ | `POST /v1/admin/purge`, tests | Retention compliance without manual jobs |

## Context engineering and harness (P2)

| ID | Feature | What it does | Status | Proof | ROI lever |
| --- | --- | --- | --- | --- | --- |
| F13 | Harness turn with trace | One bounded loop: receive → extract → remember → recall → knowledge → answer; step trace returned | ✅ | `app/harness.py`, tests, console demo | Fewer tokens, debuggable turns |
| F14 | Context packet preview | Shows what enters the model window: instructions, memory, knowledge, message; budget; drops with reasons; SHA-256 hash; read-only and audited | ✅ | `POST /v1/memory/context`, `tests/test_context_packet.py`, console **Context** tab | Smaller prompts; fewer dropped facts; faster debugging |
| F15 | MCP endpoint, eight tools | JSON-RPC over HTTP: remember, recall, forget, list_memories, chat_turn, query_knowledge, review_memory, plan_deployment | ✅ | `app/mcp.py`, `tests/test_mcp.py` | Agents reuse memory without custom glue |
| F16 | MCP tool schemas and safe errors | Input validation, unexpected-field errors, read-only annotations | ✅ | `tests/test_mcp.py` | Fewer broken tool calls |

## Guardrails and human-in-the-loop (P3)

| ID | Feature | What it does | Status | Proof | ROI lever |
| --- | --- | --- | --- | --- | --- |
| F17 | Secret refusal | Password, API key, token patterns are refused (`422`) and audited before storage or planning | ✅ | `tests/test_service.py`, `tests/test_planner.py`, `tests/test_context_packet.py` | Avoids a breach and its cost |
| F18 | Injection refusal | "Ignore previous instructions", "bypass approval", role markers refused (`422`) and audited | ✅ | `tests/test_planner.py`, `evals/planner-golden-set.jsonl` | Blocks prompt-injection paths to infrastructure |
| F19 | Quotas and cost guards | Daily turns per tenant, item cap per user, `429` with audit event | ✅ | `app/telemetry.py`, tests | Caps denial-of-wallet losses |
| F20 | Plan approval with separation of duties | A second user id must approve or reject a plan hash; self-approval denied and audited | ✅ | `POST /v1/cloud/plan/approve`, `tests/test_planner.py`, console | Stops one-person accidental spend |
| F21 | Security headers and CSP | Strict content security policy on the console, no inline scripts, no CDN | ✅ | `tests/test_console.py` | Smaller attack surface on the UI |
| F22 | Gateway identity contract | Identity headers are required; API Management + Entra parameters included | 🟡 / ⬜ | `infra/bicep/`, `SECURITY.md` | Audit-ready identity; JWT validation is roadmap R2 |

## Proof by evals (P4)

| ID | Feature | What it does | Status | Proof | ROI lever |
| --- | --- | --- | --- | --- | --- |
| F23 | Memory eval gate | 6 golden scenarios: recall, selective forgetting, stale supersede, TTL expiry, procedure reuse, empty recall | ✅ | `evals/golden-set.jsonl`, `evals/run_evals.py`, CI, console gate | Catches regressions before users do |
| F24 | Planner eval gate | 12 scenarios with expected compute, storage, region, policies, signals, and refusals | ✅ | `evals/planner-golden-set.jsonl`, `evals/run_planner_evals.py`, CI | Keeps plan quality from drifting |
| F25 | Eval HTTP endpoint | Run the golden set from a browser or CI caller | ✅ | `POST /v1/evals/run`, tests | One button to prove quality in a demo |
| F26 | Metrics and usage views | Counters including turns, recalls, refusals, plans, approvals, context previews; Prometheus text; `/v1/usage` | ✅ | `app/telemetry.py`, tests | Unit economics: cost per 1,000 turns |

## Audit and enterprise controls (P5)

| ID | Feature | What it does | Status | Proof | ROI lever |
| --- | --- | --- | --- | --- | --- |
| F27 | SHA-256 hash-chained audit | Every audit event stores `prev_hash` and `hash` per tenant and user; edits or removals are detected | ✅ | `app/audit_chain.py`, `app/audit.py`, `tests/test_planner.py` | Cuts audit prep time; supports evidence requests |
| F28 | Audit verify endpoint and console | `GET /v1/memory/audit/verify` returns valid/broken, head, first bad index; Memory and audit tab shows status and Verify button | ✅ | endpoint, tests, browser check | One click to show tamper evidence |
| F29 | Bicep reference stack | 12 modules: Container Apps, Cosmos DB, AI Search, Foundry connections, Key Vault, Log Analytics, Front Door, API Management, purge job, policy baseline, Defender, private network | ✅ compile / 🟡 live | `infra/bicep/`, CI bicep builds | No quoted prices; compute and redundancy chosen in the plan |
| F30 | Zero secrets and managed identity | Managed identity for Foundry, Search, Cosmos; no keys in code | ✅ / 🟡 live | `infra/bicep/`, `SECURITY.md` | Removes key rotation work and leak risk |
| F31 | Purge job and retention | Optional daily Container Apps Job calls the purge endpoint | ✅ / 🟡 live | `app/purge_job.py`, tests | Retention compliance on autopilot |
| F32 | Private network profile | Private endpoints, no public data access, private DNS steps | ✅ compile / 🟡 live | `infra/bicep/`, `docs/network.md` | Passes security review faster |

## Plan-first Azure operations (P6)

| ID | Feature | What it does | Status | Proof | ROI lever |
| --- | --- | --- | --- | --- | --- |
| F33 | Intent-to-cloud planner | Plain English requirement → six decision areas, Bicep parameters, `.bicepparam`, cost drivers, questions, assumptions | ✅ | `POST /v1/cloud/plan`, `app/planner.py`, 12-scenario eval | Less over-provisioning; faster architecture decisions |
| F34 | Deterministic plan hash | Same text gives the same plan and hash; approval is bound to the hash | ✅ | `tests/test_planner.py` | Repeatable review; no silent edits after approval |
| F35 | Console Cloud planner tab | Example chips, decision cards with rejected options, parameter preview and copy, approval form, receipt | ✅ | browser check | Self-serve planning without a consultant |
| F36 | One-command deploy | `azd up` with dev, stage, prod parameter files and budget alerts | 🟡 | `azure.yaml`, `infra/bicep/`, `docs/deployment.md` | Live Azure gate is yours to run |

## Product surface and developer experience

| ID | Feature | What it does | Status | Proof |
| --- | --- | --- | --- | --- |
| F37 | Product page and console | React 19 + Vite: hero, proof numbers, before/after, features, quickstart, live demo, ten tabs (demo, agent team, memory and audit, cloud planner, context, eval gate, VC swarm, architecture swarm, agent ops, learn and labs) that keep state when switching, working copy-quickstart button, FAQ, vision | ✅ | browser checks, bundle budget 104.9 kB JS / 10.3 kB CSS gzip |
| F38 | Accessibility and motion | Skip link, keyboard tabs, reduced-motion support, scrollable phone nav, no overflow at 390 px | ✅ | browser checks, tests |
| F39 | Clients and samples | Python client demo, TypeScript client, curl quickstart | ✅ | `samples/`, then quickstart |
| F40 | Documentation set | 35 docs, 15 ADRs, 48 Mermaid diagrams, link and SVG check in CI | ✅ | `docs/`, `scripts/check_docs.py` |
| F41 | Repository hygiene and CI | Tests with 95% coverage gate, two eval gates, docs check, Bicep compile, console build and size budget, issue and PR templates, Dependabot, CODEOWNERS, security policy | ✅ | `.github/workflows/ci.yml`, `tests/test_release.py` |
| F42 | Agent-readable repo and one-command start | `AGENTS.md`, `CLAUDE.md`, Copilot instructions, `llms.txt`, two Agent Skills, MCP configs (Claude Desktop, Cursor, VS Code), `compose.yaml`, `Makefile` | ✅ files checked / Docker not run | `tests/test_discoverability.py`, `docs/growth-playbook.md` | Faster evaluation and integration; agents can recommend and connect the repo without guesswork |
| F43 | Multi-agent team orchestrator | Six deterministic-by-default agents (policy, router, memory, context, planner, synthesizer) with explicit handoffs, hop cap 5, route selection, one `agents.run` audit event, counters, and `GET /v1/agents/team` + `POST /v1/agents/run` | ✅ local | `tests/test_orchestrator.py` (13 tests), `tests/test_agent_runtime.py`, `docs/multi-agent.md`, ADR 0010 | One governed path for memory, context, and planning work; clear trace for reviewers |
| F44 | Snappy console | Eight tabs that stay mounted (state kept, no refetch); hero quickstart button copies the command and confirms in place; Agent team tab has helper toggle, checkpoint list, tool guard buttons, copy answer, and tab links | ✅ browser | console checks, `TeamPanel.jsx`, `App.jsx` | Faster demo flow; less waiting, fewer lost inputs |
| F45 | Optional model synthesizer (N6) | When a Foundry model is configured, the synthesizer agent writes the final answer from the worker handoffs and marks `answer_source: model`; without a model output is unchanged; a failure falls back to the deterministic draft, marks `model_fallback`, and sets the step `warn`; blocked runs never call the model | 🟡 fake model / ✅ fallback | `tests/test_agent_runtime.py`, `_synthesis_messages` | Better final answers when wanted; no outage or vendor lock-in when the model is absent |
| F46 | Parallel fan-out (N7) | On a plan route, context and planner workers run in a two-thread pool; trace keeps fixed context-then-planner order, hops stay 5, audit log is locked for concurrent writes | ✅ local | timing + order test in `tests/test_agent_runtime.py`, `fanout` field | Lower wall time for plan runs without changing the trace contract |
| F47 | Run checkpoints and resume (N8) | Every hop saves JSON state; `GET /v1/agents/runs` lists runs; `POST /v1/agents/runs/{id}/resume` continues an interrupted run with the same handoffs or returns a completed result; in-memory default, `ECOSPHERE_CHECKPOINT_DIR` for files | ✅ local | crash-and-resume test with a file store, HTTP tests, `app/checkpoints.py`, console checkpoint buttons | Long team runs survive a restart; no repeated memory writes on resume |
| F48 | Depth-1 helper sub-agent (N9) | `helper_depth: 1` lets the memory worker spawn one read-only recall helper; depth 2+ is refused with a clear 400; helpers do not count as handoffs | ✅ local | `tests/test_agent_runtime.py`, helper card in the Agent team tab | One bounded helper for extra lookup without unbounded recursion or cost |
| F49 | Per-agent tool allow-lists and credential scopes (N10) | Every worker calls tools through `AgentToolbox`; a call outside the allow-list raises, writes `agents.tool_denied`, and increments `tool_denials`; `POST /v1/agents/tools/check` probes one call; each agent shows its credential scope | ✅ local | denied-call and HTTP tests, Agent team tool guard buttons | Blocks a read-only or planning worker from calling tools outside its role |
| F50 | VC critic swarm | 50 deterministic VC critic agents (C01–C50), each with a lens, fund, severity, conviction, one criticism, and two feature demands; ranks the 50 demanded features by weighted demand; a focus text boosts matching critics | ✅ local | `GET /v1/vc/swarm`, `POST /v1/vc/critique`, `tests/test_vc_swarm.py`, [vc-swarm.md](vc-swarm.md), ADR 0012 | One button turns live product state into a ranked, critic-backed backlog |

## Founder OS features demanded by the swarm (F51–F100)

Fifty runnable features (`V01`–`V50`). Each row has an endpoint, tests, and a
catalog mapping: `F<50+n>` = `V<n>`. Full details and the demand map are in
[founder-features.md](founder-features.md) and [vc-swarm.md](vc-swarm.md).

| ID | Feature | What it does | Proof | ROI lever |
| --- | --- | --- | --- | --- |
| F50 | VC critic swarm | 50 deterministic VC critic agents (C01–C50), each with lens, fund, severity, conviction, one criticism, and two feature demands; ranks the 50 demanded features by weighted demand; focus boosts matching critics | ✅ local — `GET /v1/vc/swarm, POST /v1/vc/critique, tests/test_vc_swarm.py, docs/vc-swarm.md, ADR 0012` | One button turns live product state into a ranked, critic-backed backlog |
| F51 | V01 Evidence ledger | Claims mapped to repo evidence with verified/counted/not-verified status | ✅ local — `POST /v1/vc/features/V01/run` | Stops a pitch from claiming what the repo cannot show |
| F52 | V02 Claim linter | Flags risky phrases (production-ready, SOC 2, 99.9%, live Azure, customer counts) and rewrites safely | ✅ local — `POST /v1/vc/features/V02/run` | One overclaim can kill a diligence call |
| F53 | V03 Traction snapshot | Live local turns, items, audit events next to paying customers: not verified | ✅ local — `POST /v1/vc/features/V03/run` | Shows usage honestly before real traction exists |
| F54 | V04 Pillar benchmark scorecard | Scores P1–P6 out of 10 with the main gap per pillar | ✅ local — `POST /v1/vc/features/V04/run` | Turns self-review into six fundable milestones |
| F55 | V05 Investor objection matrix | Five hard objections with honest answers and evidence | ✅ local — `POST /v1/vc/features/V05/run` | Answer the objection before the VC raises it |
| F56 | V06 Pricing calculator | Revenue, variable cost, fixed cost, gross profit and margin from explicit inputs | ✅ local — `POST /v1/vc/features/V06/run` | Makes pricing a model a founder can change, not a guess |
| F57 | V07 Unit economics view | Cost per 1,000 turns formula with live turn count and assumptions | ✅ local — `POST /v1/vc/features/V07/run` | Shows the cost driver before an invoice does |
| F58 | V08 Packaging scenario compare | Pilot, department, enterprise shapes side by side | ✅ local — `POST /v1/vc/features/V08/run` | Finds the land-and-expand shape with headroom |
| F59 | V09 Quote builder | Copy-ready quote with seats, term, discount; not a binding offer | ✅ local — `POST /v1/vc/features/V09/run` | Sales can respond the same day with assumptions visible |
| F60 | V10 Cost guard audit | Checks turn limit, item cap, quota counter, admin token | ✅ local — `POST /v1/vc/features/V10/run` | Prevents runaway demo spend |
| F61 | V11 Security questionnaire | Eight buyer questions with answers, evidence, and gaps | ✅ local — `POST /v1/vc/features/V11/run` | Shortens the security review loop |
| F62 | V12 Data residency guard | Allows EU or US regions only; refuses or corrects regions outside the area | ✅ local — `POST /v1/vc/features/V12/run` | Stops a plan that breaks a residency promise |
| F63 | V13 Redaction scanner | Counts and masks emails, phones, card-like numbers; returns redacted text | ✅ local — `POST /v1/vc/features/V13/run` | Keeps PII out of prompts and memory demos |
| F64 | V14 Threat model | Six threats mapped to controls and open gaps | ✅ local — `POST /v1/vc/features/V14/run` | Gives a security reviewer a map, not a slogan |
| F65 | V15 Compliance control map | GDPR, ISO 27001, and SOC 2 readiness with no certification claim | ✅ local — `POST /v1/vc/features/V15/run` | Makes readiness gaps explicit before procurement asks |
| F66 | V16 SLO status view | Local health indicators across audit chain, store, model, knowledge, checkpoints, quota | ✅ local — `POST /v1/vc/features/V16/run` | One view for an operator at 3 a.m. |
| F67 | V17 Incident runbook generator | Six phases from detect to learn with owners | ✅ local — `POST /v1/vc/features/V17/run` | Shorter, calmer incidents |
| F68 | V18 Backup and restore plan | RPO 5 min / RTO 1 hour targets and the open drill gap | ✅ local — `POST /v1/vc/features/V18/run` | Surfaces the restore drill a buyer will ask for |
| F69 | V19 Rate-limit simulator | Shows allowed or 429 for used/limit pairs and remaining turns | ✅ local — `POST /v1/vc/features/V19/run` | Sets a quota that fits the buyer before launch |
| F70 | V20 Dependency health | Optional services, active mode, and fallback for each | ✅ local — `POST /v1/vc/features/V20/run` | Shows what degrades gracefully and what does not |
| F71 | V21 Agent policy linter | Checks six agents for role, tool allow-list, credential scope, depth cap | ✅ local — `POST /v1/vc/features/V21/run` | Stops tool and role drift as agents change |
| F72 | V22 Tool audit report | Counts agent runs and denied tool calls from the audit chain | ✅ local — `POST /v1/vc/features/V22/run` | Proves a worker cannot call tools outside its role |
| F73 | V23 Plan approval queue | Pending and decided plan hashes from cloud.plan.* events | ✅ local — `POST /v1/vc/features/V23/run` | Keeps second-user approvals visible |
| F74 | V24 Eval trend runner | Runs the memory golden set and returns gate, accuracy, scenario results | ✅ local — `POST /v1/vc/features/V24/run` | Quality is a button a buyer can press |
| F75 | V25 Agent trace export | Saved checkpoints plus recent agents.run audit events | ✅ local — `POST /v1/vc/features/V25/run` | A run can be replayed and reviewed later |
| F76 | V26 Memory quality score | 0–100 score from confidence, keys, review state, entities, use | ✅ local — `POST /v1/vc/features/V26/run` | Turns memory hygiene into a watched number |
| F77 | V27 Duplicate memory scanner | Same type+key pairs and high token-overlap candidates | ✅ local — `POST /v1/vc/features/V27/run` | Less wasted context, fewer confused recalls |
| F78 | V28 Contradiction scanner | Same-key conflicts and shared-word opposing terms for human review | ✅ local — `POST /v1/vc/features/V28/run` | Catches conflicting facts before an answer does |
| F79 | V29 Retention simulator | Active items expiring within N days, by type | ✅ local — `POST /v1/vc/features/V29/run` | Previews a retention policy change safely |
| F80 | V30 Portability envelope | Versioned export JSON with SHA-256 checksum; optional additive import with audit | ✅ local — `POST /v1/vc/features/V30/run` | Answers lock-in with a testable export path |
| F81 | V31 Quickstart generator | Five real curl calls including the VC swarm and a feature run | ✅ local — `POST /v1/vc/features/V31/run` | Cuts time to a first working call |
| F82 | V32 API capability map | Groups live OpenAPI paths by area | ✅ local — `POST /v1/vc/features/V32/run` | A buyer sees the surface without reading code |
| F83 | V33 SDK snippet generator | Python and TypeScript remember/recall snippets | ✅ local — `POST /v1/vc/features/V33/run` | Starter code in the two top languages |
| F84 | V34 Curl collection | Seven commands in one bash script with tenant and user headers | ✅ local — `POST /v1/vc/features/V34/run` | One script proves the core flow |
| F85 | V35 Error catalog | Eight status codes with meaning and next action | ✅ local — `POST /v1/vc/features/V35/run` | Users recover without a support ticket |
| F86 | V36 Pilot plan generator | 30-day default plan with weekly milestones and one success metric | ✅ local — `POST /v1/vc/features/V36/run` | A pilot with a dated readout, not a feature tour |
| F87 | V37 Buyer brief generator | CTO, CISO, CFO, or VP AI one-pager with pain, proof, next step, and unverified list | ✅ local — `POST /v1/vc/features/V37/run` | Every buyer hears the proof that matters to them |
| F88 | V38 Security review pack | Present artifacts and real gaps: SBOM, pen test, SOC 2 / ISO report | ✅ local — `POST /v1/vc/features/V38/run` | An honest review package shortens diligence |
| F89 | V39 Procurement checklist | DPA, subprocessors, SLA, pricing sheet, restore drill, and more | ✅ local — `POST /v1/vc/features/V39/run` | Names the paperwork that stalls deals |
| F90 | V40 ROI brief | Time saved minus license cost, payback, and 12-month ROI from assumptions | ✅ local — `POST /v1/vc/features/V40/run` | A CFO-ready model with assumptions on the page |
| F91 | V41 Positioning statement | For / category / unlike / proof paragraph for a segment | ✅ local — `POST /v1/vc/features/V41/run` | One sentence partners can repeat |
| F92 | V42 Launch checklist | Eleven launch assets checked as files, with missing items named | ✅ local — `POST /v1/vc/features/V42/run` | Launch only on assets that exist |
| F93 | V43 Content calendar | 14 days of topics, each tied to a repo artifact | ✅ local — `POST /v1/vc/features/V43/run` | Evidence-led posts without inventing results |
| F94 | V44 Integration directory | Six clients with config path and honest proof status | ✅ local — `POST /v1/vc/features/V44/run` | Partners see what is ready and what is not |
| F95 | V45 Partner delivery kit | Five-step engagement path with a reusable artifact | ✅ local — `POST /v1/vc/features/V45/run` | Integrators can repeat a pilot without the founder |
| F96 | V46 Demo script | Eleven-step path across all nine console tabs including Architecture and Agent ops | ✅ local — `POST /v1/vc/features/V46/run` | A repeatable proof path for every demo |
| F97 | V47 Onboarding checklist | Seven checks with done state and the next setting | ✅ local — `POST /v1/vc/features/V47/run` | A new operator knows what is on and what is next |
| F98 | V48 Accessibility audit | Static checks plus the open screen-reader audit gap | ✅ local — `POST /v1/vc/features/V48/run` | Accessibility gaps visible before a buyer finds them |
| F99 | V49 Mobile QA checklist | Phone checks from CSS and browser plus the open touch-target gap | ✅ local — `POST /v1/vc/features/V49/run` | Phone readiness tracked, not assumed |
| F100 | V50 Pitch deck outline | Twelve slides including a proof slide and an honest gap slide | ✅ local — `POST /v1/vc/features/V50/run` | A closing story that survives diligence |

| F101 | Pitch, customers, and proposed pricing on the site | New landing sections: YC-style pitch (problem, why now, wedge, model, honest traction, ask), four customer segments with buyer/pain/outcome, four pricing tiers ($0 Community, $5,000 pilot, $1,500/mo Team, $40,000+/yr Enterprise) with honest framing, and how the numbers are set | ✅ browser + frontend tests | `PitchSections.jsx`, `src/test/PitchSections.test.jsx`, [pitch-and-pricing.md](pitch-and-pricing.md) | Makes the business model and buyer visible to founders and investors without fake traction |
| F102 | Agent loop and student/ATS surface | Landing shows the shipped 7-step harness loop and multi-agent handoff loop, marks the tool-calling loop as roadmap R14, gives a three-step fork guide, and lists ATS keywords mapped to real files | ✅ browser + frontend tests | `PitchSections.jsx`, [pitch-and-pricing.md](pitch-and-pricing.md) | Helps students fork and describe the work honestly in applications |
| F103 | Frontend test suite and CI coverage gate | Vitest + Testing Library + jsdom: 73 tests across all 10 panels and the API client, coverage thresholds 70% (statements, branches, functions, lines), CI runs `npm run test:coverage` before build and budget | ✅ local + CI | `src/api/console-ui/src/test/`, `vite.config.js`, `.github/workflows/ci.yml`, ADR 0013 | Catches console regressions before release without a manual browser pass |

| F104 | Architecture review swarm (60 agents) | 60 reviewer agents in 12 disciplines (HLD, LLD, agentic AI, memory, context, evals, security/identity, protocols, reliability, observability/FinOps, Azure, docs), each with one finding and two demands from catalog A01–A30; deterministic weighted ranking, focus boost, audit event `arch.swarm.run`, counters, API `GET /v1/arch/swarm` and `POST /v1/arch/review` | ✅ local tests + CI | `src/api/app/arch_swarm.py`, `tests/test_arch_swarm.py`, [architecture-swarm.md](architecture-swarm.md) | Turns architecture review into a repeatable, ranked backlog with no fake cloud or market claims |
| F105 | HLD and LLD diagram pack | C4 context, container, and component views; run lifecycle; deployment and trust boundaries; data flow; approval sequence; ER data model; turn, recall, context, orchestration, checkpoint, audit, MCP, eval, swarm, and interop flows; API map; error map; known gaps | ✅ docs check + 48 Mermaid diagrams in CI | `docs/architecture/hld.md`, `docs/architecture/lld.md`, `scripts/check_docs.py` | Readers can trace every claim to a call-level flow without reading all 2,900 lines of code |
| F106 | Modern agent concepts map | Shipped/partial/proposed/not-here status for harness, ReAct, MCP, A2A, sub-agents and handoffs, memory types, context engineering, RAG, evals, LLM-as-judge, guardrails, HITL, observability, OTel GenAI, durable execution, Entra Agent ID, agent registry, streaming, and sandboxing | ✅ docs check | `docs/architecture/agent-concepts.md`, [architecture-swarm.md](architecture-swarm.md) | Keeps the pitch honest: a student or founder can see exactly which agent ideas are real here |

| F107 | SSE run trace (A30) | `POST /v1/agents/run/stream` emits `run.started`, one `agent.step` per hop, `run.completed` with the full result, or `run.error`; the Agent ops tab shows live steps and the final answer | ✅ local tests + browser | `src/api/app/main.py`, `src/api/app/orchestrator.py`, `tests/test_platform.py`, `OpsPanel.jsx` | A caller can watch a bounded run instead of waiting blind |
| F108 | Idempotency keys (A27) | `Idempotency-Key` on mutating `/v1` calls replays the first 2xx response for 24 hours with `Idempotent-Replayed: true`; 409 on body conflict or in-flight duplicate; counter `idempotent_replays`; Agent ops replay check | ✅ local tests + browser | `src/api/app/idempotency.py`, `tests/test_platform.py`, `OpsPanel.jsx` | Safe client retries without duplicate runs, audit rows, or webhooks |
| F109 | Signed webhooks (A27) | Register up to three receivers per user; HMAC-SHA256 `X-Ecosphere-Signature: t=..,v1=..` over timestamp and raw body; events `agents.run`, `cloud.plan.created`, `cloud.plan.approved`, `arch.swarm.run`, `webhook.test`; test delivery route and UI | ✅ local tests + browser | `src/api/app/webhooks.py`, `tests/test_platform.py`, `OpsPanel.jsx` | Other systems can react to governed events and verify the sender |
| F110 | Per-agent identity tokens (A26) | Per-tenant blueprint id, stable id per team agent, locally signed HS256 tokens with scope and expiry, verify route; Entra labels are manifest only; Agent ops issue and verify panel | ✅ local tests + browser | `src/api/app/agent_identity.py`, `tests/test_platform.py`, `OpsPanel.jsx` | Each agent has its own scoped identity, with live Entra clearly marked not verified |
| F111 | A2A card and JSON-RPC surface (A25) | Public `/.well-known/agent-card.json`; `POST /a2a` `message/send`, `message/stream`, `tasks/get` over the bounded team; Agent ops card and message panel | ✅ local tests + browser | `src/api/app/a2a.py`, `src/api/app/main.py`, `tests/test_platform.py`, `OpsPanel.jsx` | External agents can discover and call the team over an A2A-shaped protocol |
| F112 | OpenTelemetry GenAI export (A24) | OTLP/HTTP JSON spans with GenAI-style names and attributes from local run records; `GET /v1/observability/genai`; `POST /v1/observability/export` sends to a configured OTLP endpoint or reports local-only mode; Agent ops traces panel | ✅ local tests + browser | `src/api/app/otel.py`, `tests/test_platform.py`, `OpsPanel.jsx` | Traces can move into a standard observability pipeline |
| F113 | Learning labs, case studies, timed mock, weak-area tracker, and setup simulator | Seventeen labs (five check real local state; ten graded design drills including five AZ-104 prerequisite labs; two AZ-305 case studies with four linked questions each), one 15-minute timed mock with six mixed AZ-305 questions, and four setup scenarios; `GET /v1/learn`, `GET /v1/learn/progress`, `POST /v1/learn/labs/{lab_id}/run`, `POST /v1/learn/mock/start`, `POST /v1/learn/mock/{mock_id}/submit`, `POST /v1/learn/simulate`; case studies and the mock return a check per question and a score; the tracker lists weak exam domains, retry labs, and the next lab from local lab audit events; findings with severity and fix, better alternative settings, modeled monthly cost with stated assumptions, and a sales summary; **Learn & labs** console tab; exam facts for AZ-304 (retired, replaced by AZ-305) and AZ-104 / AZ-204 prerequisites | ✅ local tests + browser | `src/api/app/learn.py`, `tests/test_learn.py`, `LearnPanel.jsx`, [learning-labs.md](learning-labs.md) | Shortens study time and sales discovery; shows weak areas, scored case-study practice, and risks before a customer deploys |

## Documented but not built yet

GPU and Azure ML modules, provisioned throughput, multi-region writes, a
durable audit anchor, gateway JWT validation, model-graded evals, a real
tokenizer, SDKs, and a turn that returns the context packet are **planned**,
not shipped. Checkpoints (F47) are local memory or files, not a distributed
workflow store; the model synthesizer (F45) is tested with a fake model, not a
live Foundry deployment. Each has an ID, an exit gate, and a place on
[roadmap.md](roadmap.md). If a feature is not in the tables above, do not
claim it on a slide or in a post.
