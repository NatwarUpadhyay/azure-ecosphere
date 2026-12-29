# Feature catalog — every shipped capability with its proof

This is the master list of shipped features at v1.6.0. Each row names the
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
| F37 | Product page and console | React 19 + Vite: hero, proof numbers, before/after, features, quickstart, live demo, six tabs (demo, agent team, memory and audit, cloud planner, context, eval gate) that keep state when switching, working copy-quickstart button, FAQ, vision | ✅ | browser checks, bundle budget 89.8 kB JS / 9.0 kB CSS gzip |
| F38 | Accessibility and motion | Skip link, keyboard tabs, reduced-motion support, scrollable phone nav, no overflow at 390 px | ✅ | browser checks, tests |
| F39 | Clients and samples | Python client demo, TypeScript client, curl quickstart | ✅ | `samples/`, then quickstart |
| F40 | Documentation set | 19 guides, 11 ADRs, Mermaid diagrams, link and SVG check in CI | ✅ | `docs/`, `scripts/check_docs.py` |
| F41 | Repository hygiene and CI | Tests with 95% coverage gate, two eval gates, docs check, Bicep compile, console build and size budget, issue and PR templates, Dependabot, CODEOWNERS, security policy | ✅ | `.github/workflows/ci.yml`, `tests/test_release.py` |
| F42 | Agent-readable repo and one-command start | `AGENTS.md`, `CLAUDE.md`, Copilot instructions, `llms.txt`, two Agent Skills, MCP configs (Claude Desktop, Cursor, VS Code), `compose.yaml`, `Makefile` | ✅ files checked / Docker not run | `tests/test_discoverability.py`, `docs/growth-playbook.md` | Faster evaluation and integration; agents can recommend and connect the repo without guesswork |
| F43 | Multi-agent team orchestrator | Six deterministic-by-default agents (policy, router, memory, context, planner, synthesizer) with explicit handoffs, hop cap 5, route selection, one `agents.run` audit event, counters, and `GET /v1/agents/team` + `POST /v1/agents/run` | ✅ local | `tests/test_orchestrator.py` (13 tests), `tests/test_agent_runtime.py`, `docs/multi-agent.md`, ADR 0010 | One governed path for memory, context, and planning work; clear trace for reviewers |
| F44 | Snappy console | Six tabs that stay mounted (state kept, no refetch); hero quickstart button copies the command and confirms in place; Agent team tab has helper toggle, checkpoint list, tool guard buttons, copy answer, and tab links | ✅ browser | console checks, `TeamPanel.jsx`, `App.jsx` | Faster demo flow; less waiting, fewer lost inputs |
| F45 | Optional model synthesizer (N6) | When a Foundry model is configured, the synthesizer agent writes the final answer from the worker handoffs and marks `answer_source: model`; without a model output is unchanged; a failure falls back to the deterministic draft, marks `model_fallback`, and sets the step `warn`; blocked runs never call the model | 🟡 fake model / ✅ fallback | `tests/test_agent_runtime.py`, `_synthesis_messages` | Better final answers when wanted; no outage or vendor lock-in when the model is absent |
| F46 | Parallel fan-out (N7) | On a plan route, context and planner workers run in a two-thread pool; trace keeps fixed context-then-planner order, hops stay 5, audit log is locked for concurrent writes | ✅ local | timing + order test in `tests/test_agent_runtime.py`, `fanout` field | Lower wall time for plan runs without changing the trace contract |
| F47 | Run checkpoints and resume (N8) | Every hop saves JSON state; `GET /v1/agents/runs` lists runs; `POST /v1/agents/runs/{id}/resume` continues an interrupted run with the same handoffs or returns a completed result; in-memory default, `ECOSPHERE_CHECKPOINT_DIR` for files | ✅ local | crash-and-resume test with a file store, HTTP tests, `app/checkpoints.py`, console checkpoint buttons | Long team runs survive a restart; no repeated memory writes on resume |
| F48 | Depth-1 helper sub-agent (N9) | `helper_depth: 1` lets the memory worker spawn one read-only recall helper; depth 2+ is refused with a clear 400; helpers do not count as handoffs | ✅ local | `tests/test_agent_runtime.py`, helper card in the Agent team tab | One bounded helper for extra lookup without unbounded recursion or cost |
| F49 | Per-agent tool allow-lists and credential scopes (N10) | Every worker calls tools through `AgentToolbox`; a call outside the allow-list raises, writes `agents.tool_denied`, and increments `tool_denials`; `POST /v1/agents/tools/check` probes one call; each agent shows its credential scope | ✅ local | denied-call and HTTP tests, Agent team tool guard buttons | Blocks a read-only or planning worker from calling tools outside its role |

## Documented but not built yet

GPU and Azure ML modules, provisioned throughput, multi-region writes, a
durable audit anchor, gateway JWT validation, model-graded evals, a real
tokenizer, SDKs, and a turn that returns the context packet are **planned**,
not shipped. Checkpoints (F47) are local memory or files, not a distributed
workflow store; the model synthesizer (F45) is tested with a fake model, not a
live Foundry deployment. Each has an ID, an exit gate, and a place on
[roadmap.md](roadmap.md). If a feature is not in the tables above, do not
claim it on a slide or in a post.
