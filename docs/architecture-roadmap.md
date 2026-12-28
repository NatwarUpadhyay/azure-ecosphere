# Ecosphere — Architecture Roadmap: from working prototype to enterprise platform

This is the phase-wise plan for Ecosphere. It is written for two readers:

- **A reviewer or hiring manager** who wants the full design in one place: HLD (the parts and how they connect) and LLD (the contracts, data, and rules inside each part).
- **A builder** who will take the next phase and ship it. Every phase has a scope, a design, and an exit gate that can be checked.

Status labels used in this document:

| Label | Meaning |
| --- | --- |
| ✅ | In the repo and verified locally (tests, eval gate, browser, or Bicep compile). |
| 🟡 | In the repo (code and Bicep compile, unit tests with fakes) but not verified against a live Azure subscription. |
| ⬜ | Planned in this roadmap. Not built yet. |

**HLD** = high-level design: components, boundaries, data flow, non-functional targets.
**LLD** = low-level design: module contracts, schemas, algorithms, configuration, failure rules.

Effort sizes (engineer-weeks) are rough estimates for one experienced engineer. They are not a quote.

---

## 0. Baseline: the working prototype (v1.0.0)

### 0.1 What a visitor can check today

| Evidence | Value | Where |
| --- | --- | --- |
| Unit + API tests | 222 pass; 99% branch coverage | `src/api/tests/` |
| Eval gate | 6 / 6 scenarios, recall accuracy 1.00, stale-memory violations 0 | `evals/`, runs in CI |
| API routes | 17 | `src/api/app/main.py` |
| MCP tools | 7 over JSON-RPC (`POST /mcp`) | `src/api/app/mcp.py` |
| Bicep modules | 12, plus policy baseline and Defender templates, compile with 0 errors | `infra/bicep/` |
| Decision records | 6 | `docs/adr/` |
| Console | React 19 + Vite product page, live demo, memory, audit, eval gate | `src/api/console-ui/` |
| Local mode | Full flow with no Azure account, no model, no cost | `ECOSPHERE_STORE=memory` |

All nine Mermaid diagrams in this document, `docs/architecture.md`, and the README were rendered with Mermaid 11 in a browser and draw without errors. The SVG diagrams under `docs/assets/` parse as valid XML. CI runs the tests with a branch-coverage gate (fail under 95%) and `scripts/check_docs.py` checks the diagram fences, local links, and SVG assets on every push.

The prototype is a **governed memory layer for Microsoft Foundry agents**: a memory API with a lifecycle, an optional model/embedding/knowledge path, cost guards, an MCP endpoint, and an Azure reference stack in Bicep.

### 0.2 HLD of the prototype (as built)

```mermaid
flowchart LR
    subgraph Channel
        C[Web console<br/>React in src/api/app/console]
        A[Agent or app<br/>Python / TypeScript client, MCP client]
    end

    subgraph "Ecosphere API (FastAPI, one process today)"
        MW[Security headers middleware]
        H[Harness turn]
        S[MemoryService lifecycle]
        E[Rule-based extractor]
        M[MCP endpoint]
        T[Telemetry counters<br/>in process]
        G[Eval runner]
    end

    subgraph "Data plane (pluggable store)"
        IM[InMemoryStore<br/>local + tests]
        CO[CosmosMemoryStore<br/>partition /tenant_id + vector index]
    end

    subgraph "Optional Foundry capabilities"
        FM[Chat model answer]
        EM[Embedding deployment]
        KN[Azure AI Search]
    end

    AU[(Audit log)]
    C --> MW --> H
    A --> MW
    MW --> M
    MW --> S
    H --> E
    H --> S
    S --> AU
    S --> T
    H --> FM
    H --> KN
    S --> EM
    S --> IM
    S --> CO
    G --> S
```

| Component | Responsibility | Code |
| --- | --- | --- |
| API process | HTTP routes, header identity, limits, console hosting, security headers | `app/main.py` |
| Harness | One chat turn: extract → remember → recall → knowledge → answer, with a step trace | `app/harness.py` |
| Extractor | Rule-based intents from a message: remember fact, remember procedure, forget key | `app/extraction.py` |
| Memory service | Lifecycle: remember, supersede, recall, forget, consolidate, sweep, review, purge | `app/service.py` |
| Store | `MemoryStore` protocol; in-memory and Cosmos DB adapters | `app/store.py`, `app/store_cosmos.py` |
| Answer seam | Deterministic reply, or Foundry chat model for recall answers with fallback | `app/answer.py` |
| Embeddings | Local deterministic embedder, or Foundry `text-embedding-3-small` | `app/embeddings.py` |
| Knowledge | Azure AI Search query with citations; off when not configured | `app/knowledge.py` |
| Audit | Event log for every read, write, refusal, delete, export, review, purge | `app/audit.py` |
| Telemetry | Process-local counters for usage, limits, and `/metrics` | `app/telemetry.py` |
| MCP | JSON-RPC endpoint with seven memory tools | `app/mcp.py` |
| Evals | Golden-set runner shared by CLI, CI, and `/v1/evals/run` | `app/evals.py` |
| Console | Product page + console, built with Vite, served by the API | `console-ui/`, `app/console/` |
| Purge job | Optional daily Container Apps Job calling `/v1/admin/purge` | `app/purge_job.py` |

### 0.3 LLD of the prototype

#### 0.3.1 Request path

```
request
  → security headers middleware (CSP on / and /console*, nosniff, no-referrer,
    X-Frame-Options DENY, Permissions-Policy, COOP, Cache-Control on /)
  → route handler
      → identity from headers only: X-Ecosphere-Tenant, X-Ecosphere-User
        (admin routes: X-Ecosphere-Admin-Token)
      → validation (Pydantic models in app/models.py)
      → MemoryService / harness / knowledge client
      → audit event + telemetry counter
      → JSON response (or 422 / 429 / 503)
```

Rules that hold everywhere:

- **Identity never comes from the body.** The gateway (or the caller, locally) sets the two headers.
- **Secrets are refused before storage.** `looks_sensitive()` matches password/API-key patterns, `sk-…`, bearer tokens, and AWS keys → `422` + `memory.remember.rejected` audit event.
- **Every state change writes an audit event** and bumps a usage counter.

#### 0.3.2 Memory item and lifecycle

| Field group | Fields |
| --- | --- |
| Identity | `id`, `tenant_id`, `user_id`, `type`, `key` (slot) |
| Content | `content`, `entities`, `content_vector` (1536 floats when an embedding is available) |
| Trust | `confidence`, `status`, `review_status`, `source_turn_id` |
| Time and use | `created_at`, `updated_at`, `expires_at`, `last_used_at`, `use_count` |

Status values: `active`, `superseded`, `deleted`, `expired`. Review values: `auto`, `pending`, `approved`, `rejected`.

```mermaid
stateDiagram-v2
    [*] --> active: remember (not secret, under item cap)
    active --> superseded: same type + key written again
    active --> deleted: forget (id, key, or everything) / rejected by review
    active --> expired: TTL passed (recall skips it, sweep marks it)
    superseded --> purged: inactive past retention window
    deleted --> purged: inactive past retention window
    expired --> purged: inactive past retention window
    purged --> [*]
```

TTL defaults (`app/policies.py`, kept in sync with `memory/policies/retention.yaml`): session 1 day, profile 180 days, episode 30 days, procedure none (reviewed and versioned instead).

#### 0.3.3 Recall ranking (as built)

Candidate set: active, unexpired items for the tenant + user, filtered by type and limit (vector search candidates from Cosmos when a query vector exists, else all items for the user). Then:

```
score = 0.12
      + 0.33 × keyword_overlap        (query tokens found in the item)
      + 0.22 × cosine_similarity      (query vector vs item vector; local embedder fallback)
      + 0.15 if type == profile       (profile context is always relevant)
      + 0.10 if key or entity matches the query
      + 0.10 × confidence
      + 0.10 × 0.5^(age_days / 30)    (recency half-life: 30 days)
      + min(0.05, use_count × 0.01)   (usage)
```

Hits are sorted by score, then by `updated_at`. A recalled item updates `last_used_at` and `use_count`.

#### 0.3.4 Harness turn pipeline

```
message
  1. receive      → tenant, user, message length
  2. extract      → rule-based intents; secret-like text is blocked here with a warn step
  3. remember     → remember intents; same-key write supersedes; item cap can mark the step warn
  4. recall       → ranked hits for the message (at most a small limit)
  5. knowledge    → optional: Azure AI Search passages + citations; skipped when not configured
  6. answer       → deterministic reply, or Foundry model for recall answers
                    (falls back to deterministic and reports model_fallback)
output: answer, steps[6], remembered, recalled, forgotten, rejected, limited, citations,
        answer_source, answer_model
```

Failure rules: a failed embedding never breaks a write; a failed model never breaks a reply; a failed search marks the step `warn` and the turn continues with memory only.

#### 0.3.5 Store contract

`MemoryStore` protocol: `put`, `get`, `delete`, `search_vector`, `list_for_user`, `list_all`.
Cosmos adapter: one container `memory`, partition key `/tenant_id`, upsert by id, vector index on `/content_vector`, data-plane role for the API identity (`infra/bicep/modules/cosmos.bicep`), managed identity through `DefaultAzureCredential`.

#### 0.3.6 Audit, usage, and limits

- Audit events are recorded per tenant and user (remember, recall, forget, refusal, quota block, export, consolidate, review, purge).
- Usage counters and limits are **process-local** (reset on restart): turns per tenant per UTC day, active items per user, plus counter families for refusals, model answers, fallbacks, exports, MCP calls, embeddings, knowledge queries, reviews, purges. `/v1/usage` and `/metrics` expose them.
- Hard quota in Azure is intended at API Management (optional module).

#### 0.3.7 MCP endpoint

`POST /mcp`, JSON-RPC over HTTP, same headers and rules as REST. Tools: `remember`, `recall`, `forget`, `list_memories`, `chat_turn`, `query_knowledge`, `review_memory`.

#### 0.3.8 Console

React 19 + Vite source in `src/api/console-ui/`, bundle committed in `src/api/app/console/`. The API serves it with a strict CSP (`default-src 'self'`, `script-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'`), `X-Frame-Options: DENY`, `nosniff`, `no-referrer`, and `no-cache` on `/`.

#### 0.3.9 Quality gates

- 222 unit and API tests at 99% branch coverage (including release-consistency checks): lifecycle, TTL, supersede, forget, secret refusal, tenant isolation, extraction, harness turns, audit, model seam and fallback, embeddings, vector search, knowledge, review, purge, export, usage, limits, metrics, MCP, console headers; plus HTTP validation edges, blank identity headers, MCP invalid payloads and notifications, client HTTP/credential/fallback paths, Cosmos adapter round-trips, telemetry scopes, eval runner failure modes, and edge branches across the service and harness.
- Eval gate: 6 golden scenarios with a deterministic clock; thresholds recall accuracy ≥ 0.9, stale violations = 0; exits non-zero on regression; runs in CI with the tests and a Bicep compile.

#### 0.3.10 Configuration surface

`ECOSPHERE_STORE`, `ECOSPHERE_COSMOS_ENDPOINT`, `ECOSPHERE_COSMOS_DATABASE`, `ECOSPHERE_COSMOS_CONTAINER`, `ECOSPHERE_ANSWER_MODE`, `ECOSPHERE_FOUNDRY_ENDPOINT`, `ECOSPHERE_FOUNDRY_DEPLOYMENT`, `ECOSPHERE_FOUNDRY_API_VERSION`, `ECOSPHERE_FOUNDRY_API_KEY` (local test only), `ECOSPHERE_FOUNDRY_TOKEN_SCOPE`, `ECOSPHERE_DAILY_TURN_LIMIT`, `ECOSPHERE_MAX_ITEMS_PER_USER`, `ECOSPHERE_EMBEDDING_MODE`, `ECOSPHERE_FOUNDRY_EMBEDDING_DEPLOYMENT`, `ECOSPHERE_EMBEDDING_DIMENSIONS`, `ECOSPHERE_KNOWLEDGE_ENDPOINT`, `ECOSPHERE_KNOWLEDGE_INDEX`, `ECOSPHERE_KNOWLEDGE_API_KEY` (local test only), `ECOSPHERE_KNOWLEDGE_API_VERSION`, `ECOSPHERE_KNOWLEDGE_TOKEN_SCOPE`, `ECOSPHERE_ADMIN_TOKEN`, `ECOSPHERE_PURGE_RETENTION_DAYS`.

### 0.4 Gap register: what separates the prototype from an enterprise platform

| # | Gap | Why it matters | Phase |
| --- | --- | --- | --- |
| G1 | No live `azd up` run; Azure paths tested with fakes only | Trust: a template that has never deployed is a claim, not a product | 1 |
| G2 | No live record of latency, failures, and cost per 1,000 turns | Buyers ask "what will this cost and how fast is it" | 1 |
| G3 | Rule-based extraction only; no model extractor, no semantic dedupe, no contradiction detection | Memory quality is the product | 2 |
| G4 | Recall returns one score; no "why was this recalled" breakdown | Trust and debugging for platform teams | 2 |
| G5 | Eval set has 6 scenarios | Too small to prove quality across tenants and inputs | 2 |
| G6 | Process-local quotas and counters; no distributed limit | Limits reset on restart and do not hold across replicas | 3, 4 |
| G7 | No agent registry, scopes, or team memory | Real platforms run many agents per tenant | 3 |
| G8 | No policy engine for per-tenant retention, consent, and residency | Compliance is per tenant, not global | 3 |
| G9 | No admin surface with Entra ID sign-in | Ops needs an audited control plane | 3 |
| G10 | Audit log is an in-process list, not append-only WORM | Regulated buyers need tamper-evident audit | 3 |
| G11 | No async worker for writes, consolidation, or embeddings | One slow dependency slows the turn; no retries | 4 |
| G12 | Single region; no failover drill | Continuity targets (RPO ≤ 5 min, RTO ≤ 1 h) are unproven | 1, 4 |
| G13 | No SLOs, alerts, error budget, or load-test baseline | Operations without numbers is hope | 4 |
| G14 | No formal threat model or pen-test record | Security review will ask | 4 |
| G15 | One Python client and one TypeScript file; no .NET SDK, no native Foundry tool registration | Adoption friction | 5 |
| G16 | No assurance pack (control matrix, DPIA, residency, evidence) | Enterprise procurement gates | 6 |

---

## 1. Target HLD (end state after Phase 6)

```mermaid
flowchart TB
    subgraph Edge["Edge and channels"]
        WEB[Web console]
        TEAMS[Teams / Copilot Studio / M365 Copilot]
        APP[Apps and agents via SDK, MCP, REST]
    end

    subgraph Gateway["Gateway plane"]
        FD[Front Door + WAF<br/>global entry, health probe, failover]
        APIM[API Management<br/>Entra JWT validation, quotas, token limits,<br/>tenant/user claims to headers]
    end

    subgraph Runtime["Agent and API runtime"]
        AG[Foundry Agent Service]
        API[Ecosphere Memory API<br/>stateless replicas, zone redundant]
        WK[Workers<br/>extraction, dedupe, embeddings, export, purge]
    end

    subgraph Data["Data plane"]
        COS[(Cosmos DB<br/>memory items + policy docs<br/>partition /tenant_id)]
        AUD[(Immutable audit store<br/>hash chain, WORM)]
        SRCH[(Azure AI Search<br/>knowledge index)]
        SB[(Service Bus<br/>async jobs)]
        KV[(Key Vault<br/>CMK, admin token)]
    end

    subgraph Control["Governance control plane"]
        REG[Agent registry + scopes]
        POL[Policy engine<br/>TTL, consent, residency]
        ADM[Admin console with Entra ID]
        REVIEW[Review and approval queue]
    end

    subgraph Ops["Observability and assurance"]
        OBS[App Insights + Log Analytics<br/>traces, metrics, SLOs, alerts]
        SIEM[Microsoft Sentinel<br/>audit export]
        EVAL[Eval gate and quality dashboard]
    end

    WEB --> FD
    TEAMS --> FD
    APP --> FD
    FD --> APIM
    APIM --> AG
    APIM --> API
    AG --> API
    API --> COS
    API --> AUD
    API --> SRCH
    API --> SB --> WK
    WK --> COS
    WK --> SRCH
    API --> POL
    POL --> COS
    ADM --> REG
    ADM --> REVIEW
    REG --> POL
    API --> OBS
    WK --> OBS
    AUD --> SIEM
    EVAL --> OBS
    KV -. keys .-> API
    KV -. keys .-> COS
```

### Planes and owned components

| Plane | Owns | Data it touches | Failure rule |
| --- | --- | --- | --- |
| Edge and channels | Who is talking to the agent | user message, token | fail closed at WAF; no direct origin access |
| Gateway | Authentication, quota, header injection, token limits | token claims, counters | fail closed; 401/429 before the API |
| Agent runtime | Reasoning, tool choice, prompt | message, recalled memory, knowledge | model failure falls back to deterministic reply |
| Memory data plane | Durable state: items, audit, vectors | tenant and user data | Cosmos is the source of truth; replicas are stateless |
| Workers | Background quality work: extraction, dedupe, retries, purge | queued jobs, memory items | at-least-once with idempotent handlers |
| Governance control plane | Rules per tenant and agent: TTL, scopes, consent, residency, review | policy docs, registry | last known good policy cached; deny on unknown |
| Observability and assurance | Evidence: traces, metrics, SLOs, audit export, eval results | telemetry | never on the request path |

### Non-functional targets (targets, to be proven by the phase gates)

| Area | Target | Proven by |
| --- | --- | --- |
| Availability | 99.9 % monthly for the memory API (single region, zone redundant) | Azure Monitor + load test + failover drill (Phase 4) |
| Latency | Recall p95 < 150 ms; full deterministic turn p95 < 400 ms; model turn p95 < 2.5 s | Load test with recorded percentiles (Phase 1, re-run Phase 4) |
| Continuity | RPO ≤ 5 minutes, RTO ≤ 1 hour | Restore and failover drill reports (Phase 1, Phase 4) |
| Tenancy | Strong isolation by `tenant_id`; no cross-tenant read path | Isolation tests, Cosmos partition key, gateway claim mapping |
| Security | No keys in code or config; managed identity everywhere; CMK optional | Key Vault/RBAC review, threat model, pen-test remediation (Phase 4) |
| Cost visibility | Cost per 1,000 turns, split by turns, model, embeddings, knowledge, storage | Measured cost sheet (Phase 1), FinOps dashboard (Phase 4) |
| Memory quality | Recall accuracy ≥ 0.9, stale-memory violations = 0 on the golden set; expanded later | Eval gate in CI (today and every phase) |
| Change safety | Every schema or API change is additive or versioned | API versioning policy + contract tests (Phase 5) |

---

## 2. Phase overview

| Phase | Theme | Outcome | Exit gate (short) | Size (est.) |
| --- | --- | --- | --- | --- |
| **1** | Verified cloud foundation | The stack in this repo is deployed and measured for real | Deploy record, smoke test, restore drill, load test, cost sheet | 2–3 weeks |
| **2** | Memory quality engine | Memory is accurate, explainable, and measured on a real eval set | 50+ scenario eval gate, dedupe worker tests, score breakdown shipped | 4–6 weeks |
| **3** | Governance control plane | Tenants configure policy, agents, and review; audit is tamper-evident | Policy engine tests, admin API + Entra sign-in, WORM audit, DSAR flow | 5–7 weeks |
| **4** | Reliability, scale, and cost | Multi-replica, multi-region, SLO-driven, cost-measured | SLO dashboard, failover drill, chaos run, threat model, cost per 1,000 turns | 5–7 weeks |
| **5** | Ecosystem and channels | Agents use it without glue code | SDKs, native Foundry tool registration, channel kit, versioning policy | 4–6 weeks |
| **6** | Assurance and certification readiness | Enterprise procurement can clear it | Control matrix, DPIA, evidence automation, benchmark report | 4–6 weeks |

---

## 3. Phase details

### Phase 1 — Verified cloud foundation

**Why it matters:** every Azure path in the repo is currently compiled and tested with fakes, not deployed. A platform is trusted when a stranger can run one command and read the proof: it deployed, it answered, it restored, it held latency, and it cost this much.

**Scope**

- Run `azd up` in dev, stage, and prod parameters; fix what the real cloud reveals.
- Verify the Azure paths end to end: Cosmos adapter and vector index, Foundry chat answer, Foundry embeddings, Search knowledge + citations, managed identity roles, Key Vault, optional private network, optional API Management and Front Door, optional purge job.
- Add a deploy pipeline stage that runs a smoke test against the new environment.
- Run the restore drill from `docs/continuity.md`, the load test from `scripts/load_test.py`, and the cost method.
- Publish the evidence: a deployment record, smoke-test output, latency percentiles, restore timings, cost per 1,000 turns.

**HLD delta:** no new components. The existing modules are verified and wired; the pipeline gains a post-deploy smoke stage. The architecture diagram gets a "verified" stamp per edge.

**LLD**

- *Deployment pipeline* (`deploy.yml` → `deploy` job): login with OIDC → `azd up` → wait for `/healthz` → smoke test → publish evidence artifact. On failure, roll back to the previous revision (`az containerapp revision copy` of the last good revision).
- *Smoke test spec* (`scripts/smoke_test.py`): health; remember + recall across two sessions; supersede; forget; secret refusal `422`; MCP `initialize` + `tools/list`; knowledge query when configured; `/v1/usage` counters; `/metrics` reachable and private when a gateway is on.
- *Restore drill:* follow `docs/continuity.md`; record restore point, elapsed time, and data loss window; write the measured RTO into the runbook.
- *Load test:* `scripts/load_test.py` against the stage URL, concurrency sweep 5 → 25 → 50, record p50/p95/p99 and errors; store the JSON under `docs/evidence/phase-1/`.
- *Cost sheet:* run a fixed window (for example 1,000 turns), read Cost Management per resource, divide by turns; report cost per 1,000 turns split by Container Apps, Cosmos DB, model, embeddings, Search. State the assumptions (answer mode, embedding mode, knowledge on or off).
- *Failure findings log:* every fix found during the first real deploy is recorded as an ADR addendum or an issue.

**Exit gate**

- [ ] `azd up` succeeded in at least one Azure subscription; health and smoke test pass on the deployed URL.
- [ ] Evidence files exist in `docs/evidence/phase-1/` and are linked from the README status block.
- [ ] Restore drill done; measured RTO recorded (target ≤ 1 hour).
- [ ] Load test percentiles recorded and compared with the latency targets.
- [ ] Cost per 1,000 turns reported with assumptions.

**Risks:** Azure quota or region limits; Foundry model availability; private DNS pitfalls; RBAC propagation lag. Mitigation: run in dev first, keep the network optional, record each failure in the evidence log.

**LinkedIn proof point:** "I did not just write Bicep — I deployed it, loaded it, restored it, and measured what 1,000 conversations cost."

---

### Phase 2 — Memory quality engine

**Why it matters:** a memory store is only as good as what it remembers and what it refuses to recall. Six scenarios prove the loop; enterprise buyers ask about accuracy, wrong memories, and "why did the agent say that". This phase turns memory quality into a measured engine.

**Scope**

- **Extractor v2:** optional model extractor with a strict JSON schema, rule fallback, confidence calibration, and per-tenant switch.
- **Semantic dedupe and merge:** near-duplicate detection, merge rules, and a worker that runs consolidation on demand and on schedule.
- **Contradiction handling:** conflicting values for the same slot or entity are flagged, superseded, or queued for review based on confidence.
- **Recall explainability:** every recall hit returns its score breakdown and the reason labels.
- **Recall planner:** assemble a context budget (profile always, top-k episodes, top-k procedures, token cap) instead of a flat list.
- **Eval harness v2:** 50+ scenarios with competency tags, per-tenant fixtures, adversarial cases, and a quality dashboard.
- **Shadow mode:** new extraction or ranking runs beside the current one and is compared before it is promoted.

**HLD delta**

```mermaid
flowchart LR
    T[Turn] --> EXT[Extractor v2<br/>rules + optional model]
    EXT --> POL[Secret + policy guard]
    POL --> SVC[MemoryService]
    SVC --> PLAN[Recall planner<br/>token budget + ranking]
    PLAN --> RSP[Recall response<br/>hits + score breakdown]
    SB[(Service Bus queue)] --> W1[Consolidation worker<br/>dedupe, merge, expire]
    SB --> W2[Embedding backfill worker]
    SB --> W3[Review queue builder]
    W1 --> COS[(Cosmos DB)]
    W2 --> COS
    T --> SB
```

**LLD**

- *Extractor v2 contract:*
  ```json
  {
    "intents": [
      {
        "op": "remember",
        "type": "profile | episode | procedure | session",
        "key": "currency",
        "content": "User prefers EUR currency and short answers",
        "confidence": 0.0,
        "entities": ["currency"],
        "ttl_days": null
      }
    ],
    "model": "gpt-4o-mini",
    "prompt_version": "extract-v2",
    "tokens": 0
  }
  ```
  Validation: JSON schema check; unknown ops are dropped; `content` > max length is rejected; the secret guard runs before AND after the model (a model can rephrase a secret into clean text, so the original message is also scanned).
- *Calibration:* bucket confidence by prompt version and compare predicted vs accepted rates from eval runs; a model that is overconfident is capped per bucket.
- *Dedupe rule:* two active items of the same type and key are merged (already one active per key). For key-less items: cosine similarity ≥ 0.92 and same type and same user → candidate merge, keep the higher confidence, lengthen content only if it adds tokens, keep both ids in an audit event. A merge is reversible (audit stores both ids).
- *Contradiction rule:* new keyed write always supersedes; if the new item's confidence is below the tenant threshold (default 0.6) the new item is stored as `pending` review and does not enter recall until approved. Eval gate adds a stale-violation scenario for this.
- *Recall planner:*
  ```
  budget = tenant context budget (default 800 tokens)
  1. profile items: all active, sorted by score, until 40% of budget
  2. episodes: top-k (default 3) with score ≥ 0.35, until 80% of budget
  3. procedures: top-k (default 2) with score ≥ 0.35, until 100% of budget
  each included hit carries: score, parts {keyword, semantic, confidence, recency, usage, type_prior, entity}, reason labels
  ```
- *Eval format* (`evals/golden-set.jsonl` extended): each scenario has `id`, `competency`, `tenant`, `turns[]` (message, expect_remembered, expect_recalled, expect_answer_contains, expect_refused), and `checks[]`; thresholds file adds `per_competency_min`, `precision_at_k`, `refusal_rate`, `cost_per_scenario`. Competencies: accurate retrieval, test-time learning, selective forgetting, stale-memory rejection, procedural reuse, multi-session action, adversarial secrecy, tenant isolation.
- *Shadow mode:* `ECOSPHERE_EXTRACT_V2=shadow` runs both extractors, records differences to the audit log and metrics, and keeps v1 as the writer until the eval gate shows no regression and a minimum diff review is signed off in an ADR.
- *Worker design:* Service Bus queue `memory-jobs`, message `{job: "dedupe" | "embed" | "review_scan", tenant_id, user_id, item_id?, requested_at}`; handler idempotent by `(job, item_id, version)`; dead-letter after 5 attempts with an alert.

**Exit gate**

- [ ] Eval gate: ≥ 50 scenarios, all competencies pass; recall accuracy ≥ 0.9 overall and ≥ 0.85 per competency; stale violations 0; adversarial secrecy 100 % refused.
- [ ] Recall response includes `score_parts` and `reasons` for every hit; console shows the breakdown.
- [ ] Dedupe, merge, and contradiction rules covered by tests, including reversal.
- [ ] Extractor v2: schema validation, secret re-scan, fallback to rules on any model failure; contract tests with fakes.
- [ ] Shadow-mode report exists; promotion decision recorded as an ADR.

**Risks:** model cost per turn; extractor hallucinating facts; over-merging memories. Mitigation: rules stay the default until shadow data is good; merge only at high similarity with audit; per-tenant model switch; token caps.

**LinkedIn proof point:** "50+ eval scenarios in CI — including 'do not reuse stale memory' and 'do not store secrets' — and every recalled fact comes with the reason it was recalled."

---

### Phase 3 — Governance control plane

**Why it matters:** enterprises do not buy a global default; they buy rules they control per tenant, per agent, and per region. They also need to prove who accessed what, answer a data-subject request in hours, and let an auditor check the trail without trusting the app.

**Scope**

- **Agent registry and scopes:** register agents per tenant, give each agent a memory namespace and allowed types/keys; audit records the agent id.
- **Team memory with access rules:** shared team items (type `team`) with readers/writers lists; isolation tests cover agent and team boundaries.
- **Policy engine:** per-tenant policy document (TTL overrides per type, confidence threshold for review, consent flags, retention window, residency region, allowed model deployments, feature switches). Policy is versioned and audited.
- **Admin API and console with Entra ID:** list tenants/agents, read policy, change policy (four-eyes approval optional), view review queue, trigger export or purge. Signed-in admin with role checks; all admin actions audited.
- **Tamper-evident audit:** append-only audit store with a hash chain (`event_hash = H(prev_hash + canonical_event)`); daily chain checkpoint; export to Microsoft Sentinel / Log Analytics with a WORM storage copy.
- **DSAR automation:** one admin call produces the export bundle (items + audit), and forget-all plus non-active purge runs under the retention policy, with a completion record.
- **Customer-managed keys:** optional Cosmos DB and Storage CMK through Key Vault; documented cost and rotation steps.

**HLD delta:** adds a control plane that the data plane reads from. Policy is cached in the API with a short TTL and a version tag; if no policy is cached, the safe default policy applies.

```mermaid
flowchart LR
    ADM[Admin console<br/>Entra ID sign-in] --> ADMAPI[Admin API]
    ADMAPI --> REG[(Agent registry)]
    ADMAPI --> POLDOC[(Policy documents<br/>versioned)]
    POLDOC -->|cached with version| API[Memory API]
    API --> AUD[(Audit store<br/>hash chain)]
    AUD -->|daily checkpoint + WORM copy| SIEM[Sentinel / Log Analytics]
    API --> TEAM[(Team memory + ACL)]
```

**LLD**

- *Policy document schema (stored per tenant, `docType: policy` in Cosmos):*
  ```json
  {
    "tenant_id": "contoso",
    "version": 7,
    "ttl_days": {"session": 1, "profile": 180, "episode": 30, "procedure": null},
    "review_threshold": 0.6,
    "allowed_types": ["session", "profile", "episode", "procedure", "team"],
    "features": {"model_answers": true, "knowledge": true, "mcp": true},
    "retention": {"inactive_purge_days": 30, "audit_keep_days": 400},
    "residency": "swedencentral",
    "updated_by": "admin@contoso.com",
    "updated_at": "2026-12-28T10:00:00Z"
  }
  ```
  Reads: `X-Ecosphere-Tenant` → policy key, cached 30 s with `version`; a policy change bumps `version` and writes an audit event. Unknown fields are ignored; invalid policy is rejected at write time (422).
- *Agent identity:* header `X-Ecosphere-Agent` (from the gateway claim or SDK). Items carry `agent_id`; default agent `default`. Recall filters by agent visibility: own items + shared team items + tenant-wide profile items flagged `shared: true`.
- *Team memory:* item fields `scope: "user" | "team"`, `readers[]`, `writers[]`; a recall from a user includes team items where the user is in `readers`; tests cover a non-reader getting zero hits.
- *Audit hash chain:* each event stores `seq`, `prev_hash`, `event_hash`. A verifier job recomputes the chain and alerts on a break. Log Analytics is the query surface; the hash chain is the integrity proof.
- *Admin API (new, versioned `/v1/admin/*`):* `GET/PUT /v1/admin/policy`, `GET /v1/admin/agents`, `POST /v1/admin/agents`, `GET /v1/admin/agents/{id}/policy`, `GET /v1/admin/review-queue`, `POST /v1/admin/dsar/export`, `POST /v1/admin/dsar/erase`, `GET /v1/admin/audit/verify`. Auth: Entra ID bearer token validated at the gateway; the API checks scopes (`Ecosphere.Admin.Read`, `Ecosphere.Admin.Write`) from the token claims passed as headers.
- *DSAR flow:* request → export bundle (items all statuses + audit) to a signed URL (Storage, short TTL) → erase (forget-all + purge non-active outside retention) → completion record with hashes → both steps audited.

**Exit gate**

- [ ] Policy engine tests: defaults, per-tenant overrides, invalid policy rejection, cache version bump, audit on every change.
- [ ] Team and agent isolation tests pass (non-reader, cross-agent, cross-tenant).
- [ ] Audit verify job passes on a clean chain and alerts on a tampered event.
- [ ] Admin API authz tests: wrong scope `403`, missing token `401`; admin console works with Entra ID in a live dev deployment.
- [ ] DSAR export + erase completes and is audited end to end.

**Risks:** policy drift between gateway and API; too many knobs. Mitigation: one policy document and one owner; gateway keeps only authentication and hard quotas; every new knob defaults to today's behaviour.

**LinkedIn proof point:** "Each tenant brings its own rules — TTL, review threshold, residency, retention — and the audit trail is hash-chained so an auditor can verify it."

---

### Phase 4 — Reliability, scale, and cost

**Why it matters:** a memory layer sits on the critical path of every agent turn. It must survive a restart, a bad deploy, a dependency outage, and a region outage, and it must keep cost predictable while it does.

**Scope**

- **Stateless replicas with distributed limits:** move usage counters and daily limits from process memory to Cosmos (atomic increment) or Redis; quotas hold across replicas.
- **Async write-behind path:** optional queue for non-critical work (embedding backfill, consolidation, audit shipping) so a slow dependency never holds the turn.
- **Idempotency:** `Idempotency-Key` header on writes; replay returns the first result; stored for 24 h.
- **Multi-region active/passive:** Cosmos DB second region (already an option), Front Door priority failover (already an option); run a real failover drill and record RTO/RPO.
- **Autoscale and backpressure:** Container Apps scale rules on concurrency; `429` with `Retry-After`; request timeouts and circuit breaker around Foundry and Search.
- **SLOs, alerts, runbooks:** define SLOs per endpoint, error budget policy, alerts (5xx rate, p95 latency, Cosmos throttles 429, model fallback spike, dead-letter depth, quota blocks), and one runbook per alert.
- **Security review:** STRIDE threat model for the whole system, dependency and secret scanning in CI, rate limiting against abuse, a penetration test (or an internal red-team pass) with tracked remediation.
- **Cost model:** measured cost per 1,000 turns at three profiles (deterministic, model answer, model + embeddings + knowledge); FinOps dashboard; budget alerts.

**HLD delta**

```mermaid
flowchart LR
    U[Channels] --> FD[Front Door<br/>health probe + failover]
    FD --> R1[API replicas<br/>region A, zone redundant]
    FD -. failover .-> R2[API replicas<br/>region B]
    R1 --> COS[(Cosmos DB<br/>multi-region)]
    R2 --> COS
    R1 --> REDIS[(Distributed counters<br/>Cosmos or Redis)]
    R1 --> SB[(Service Bus + DLQ)]
    SB --> WK[Workers<br/>autoscale by queue length]
    R1 --> OBS[SLO dashboard + alerts]
    WK --> OBS
```

**LLD**

- *Distributed quota:* Cosmos item `id = quota:{tenant}:{yyyy-mm-dd}` in the tenant partition, `patch` with `incr` on `turns`; if `turns > limit` return `429` + audit once per day per tenant; fallback to process counter if Cosmos write fails (fail-open for availability, logged).
- *Idempotency:* key store in Cosmos with TTL 24 h: `{key, tenant_id, request_hash, status_code, response_body}`; a replay with a different body returns `409`.
- *Circuit breaker:* per dependency (Foundry chat, embeddings, Search); closed → open after 5 failures in 30 s, half-open after 30 s; open state marks the harness step `warn` and uses the fallback path (already the rule today).
- *Failover drill:* stop region A (scale to zero or block Front Door origin), measure time to 100 % success on region B, measure Cosmos replication lag, record RPO/RTO, fail back.
- *SLO examples:* availability 99.9 % (28-day rolling), recall p95 < 150 ms, turn p95 < 400 ms deterministic / 2.5 s model, secret refusal success 100 % (compliance-type SLO), stale-memory eval = 0 violations (release gate).
- *Error budget policy:* if a month's budget is spent, feature work pauses and reliability work is prioritized until the budget recovers.
- *Threat model (STRIDE) highlights:* spoofing identity headers (mitigation: gateway strips inbound headers and injects from claims); tampering memory (audit hash chain + review workflow); repudiation (hash chain + Sentinel); information disclosure (tenant partition + ACL tests + CMK); denial of service (gateway quotas + distributed limits + backpressure); elevation via MCP (tool scopes mirror REST authz).

**Exit gate**

- [ ] Two API replicas hold the daily limit correctly under a concurrent test.
- [ ] Idempotency replay test passes; different-body replay returns `409`.
- [ ] Failover drill recorded with measured RTO and RPO; runbook updated with real numbers.
- [ ] SLO dashboard live with alerts; one runbook per alert.
- [ ] Threat model document with mitigations and owners; dependency/secret scanning in CI; pen-test findings tracked and high findings closed.
- [ ] Cost per 1,000 turns for three profiles, with a budget alert configured.

**Risks:** distributed counters add a dependency on every turn; multi-region Cosmos cost; too many alerts. Mitigation: quota check cached locally with a short TTL and reconciled in Cosmos; alerts only on symptoms users feel.

**LinkedIn proof point:** "I took one region down on purpose, measured the failover, and published the RTO, the RPO, and the cost per 1,000 turns."

---

### Phase 5 — Ecosystem and channels

**Why it matters:** developers adopt what is easy to call. The memory API must be reachable from the languages and agent tools teams already use, without each team writing its own glue or losing the governance guarantees.

**Scope**

- **SDKs:** Python (package), .NET (NuGet), TypeScript/Node (npm) — generated or hand-written against the OpenAPI spec, with retry, idempotency key, tenant/user headers, and typed errors.
- **Native Foundry tool registration:** publish the OpenAPI tool spec and an MCP server config so a Foundry Agent Service agent can add Ecosphere as tools in minutes.
- **MCP hardening:** authentication, tool scopes (agent can only call allowed tools), pagination for list, structured errors, and a reference config for Claude Desktop, Cursor, VS Code, and Foundry.
- **Channel kit:** Copilot Studio and Microsoft Teams samples: agent instructions, tool wiring, and a demo flow with memory + citations.
- **Reference apps:** one small end-to-end app (for example an internal IT helpdesk agent) that uses the SDK, team memory, and knowledge with citations.
- **API versioning and compatibility:** `/v1` stability promise, deprecation policy, contract tests in CI, OpenAPI diff check on every PR.
- **Docs site:** publish docs/ as a searchable site; quickstarts per language; recipes (preferences, procedures, consent).

**HLD delta:** no core change. New consumers (SDKs, channels) call the same gateway and API. Contract tests become a release gate.

**LLD**

- *Error envelope (all SDKs):* `{ "error": { "code": "quota_exceeded", "message": "...", "retryable": false, "details": {} } }`; SDKs map codes to typed exceptions.
- *Retry policy:* retry only `429` (honor `Retry-After`) and `5xx` with jitter, max 3 attempts; `4xx` other than 429 never retried; writes send an idempotency key so retries are safe.
- *MCP scope mapping:* tool `remember` needs `Ecosphere.Memory.Write`; `recall`, `list_memories` need `Ecosphere.Memory.Read`; `review_memory` needs `Ecosphere.Review.Write`; `chat_turn` needs both read and write; scopes come from the token through the gateway.
- *Contract tests:* OpenAPI spec checked in CI; SDKs run against a contract mock generated from the spec plus the live local API.
- *Versioning:* breaking changes only in `/v2`; additive fields are allowed in `/v1`; a deprecation header and 90-day notice for removals.

**Exit gate**

- [ ] Python, .NET, and TypeScript SDKs pass the same contract test suite against the local API.
- [ ] A Foundry agent (or a local MCP client) uses memory tools end to end with scoped auth.
- [ ] Copilot Studio / Teams sample documented with screenshots from a live dev tenant.
- [ ] OpenAPI diff check runs in CI and blocks breaking changes.

**Risks:** SDK drift; channel portal steps that need tenant admin rights. Mitigation: one OpenAPI source, generated clients, portal steps written as a checklist with screenshots.

**LinkedIn proof point:** "Call it from Python, .NET, TypeScript, or MCP — one contract, one governance model."

---

### Phase 6 — Assurance and certification readiness

**Why it matters:** big companies do not deploy from a GitHub README alone. They ask for a control matrix, a privacy impact assessment, residency evidence, and reproducible benchmark results. This phase makes the assurance pack a product artifact, not a sales email.

**Scope**

- **Control matrix:** map every control to the code and infrastructure that implements it and to the evidence that proves it (for example: access control → gateway Entra ID + RBAC → Bicep + test report). Cover SOC 2-style trust criteria and ISO 27001-style annex controls at a readiness level, clearly marked as "readiness, not certification".
- **Privacy pack:** DPIA template, records of processing, data retention schedule by memory type, DSAR runbook (built in Phase 3), sub-processor list (Azure services).
- **Residency and sovereignty:** deploy profiles per region with explicit region pinning in Bicep; evidence that no resource leaves the chosen geography (multi-region only inside the allowed geography).
- **Continuous compliance evidence:** scheduled jobs that export policy compliance, Defender recommendations, audit-chain verification, and eval results into an evidence bucket with a dated manifest.
- **Reproducible benchmark:** publish the eval gate results, load-test percentiles, and cost per 1,000 turns with the exact commit and parameters, so anyone can re-run them.
- **Release and disclosure process:** semantic versioning, changelog, security policy, CVE response window, signed releases (SBOM + provenance attestation in CI).

**HLD delta:** an evidence plane that consumes outputs from ops and audit; nothing new on the request path.

**LLD**

- *Evidence manifest:* `evidence/{date}/manifest.json` listing artifacts (eval result JSON, load test JSON, audit verify report, policy compliance export, cost sheet) with SHA-256 hashes and the git commit; stored in an immutable Storage container.
- *Control record schema:* `{control_id, framework, statement, implementation (paths), evidence (artifact keys), test (test id or drill), owner, last_checked, status}`.
- *SBOM:* CycloneDX for Python and Node dependencies per release; provenance attestation from the build pipeline; dependency and container scanning gates on every release.
- *Benchmark protocol:* fixed hardware/SKU profile, fixed golden set version, 3 runs, report median and spread; publish the parameters next to the numbers.

**Exit gate**

- [ ] Control matrix covers identity, access, change, operations, data protection, incident response; each row has a path, a test or drill, and a dated evidence artifact.
- [ ] Privacy pack reviewed (DPIA template, retention schedule, DSAR runbook).
- [ ] Region-pinned deploy profile tested; evidence manifest generated automatically.
- [ ] Release pipeline produces SBOM and provenance; benchmark report published with commit and parameters.

**Risks:** scope creep toward formal certification (which needs an auditor). Mitigation: label everything "readiness"; buy the audit only with a real customer.

**LinkedIn proof point:** "Readiness pack, not a badge: every control maps to code, a test, and dated evidence."

---

## 4. Why this is more than an MVP

| Dimension | Typical AI MVP / demo | Ecosphere today (v1.0.0) | Target (end of roadmap) |
| --- | --- | --- | --- |
| Memory model | Chat history or one vector table | 4 memory types, key slots, TTL, supersede, forget, consolidate, review, purge | + dedupe, contradiction rules, recall planner, explainable scores |
| Quality | Manual testing | 222 tests (99% branch coverage) + 6-scenario eval gate in CI, thresholds that fail the build | 50+ scenarios, per-competency thresholds, shadow mode, benchmark report |
| Security | API key in env | Managed identity, secret refusal, tenant isolation tests, CSP console, strict headers | + policy engine, tamper-evident audit, CMK, threat model, pen-test fixes |
| Governance | None | Audit trail, export, limits, review, admin purge, retention policy file | + agent registry, team ACLs, per-tenant policy, Entra admin console, DSAR automation |
| Operations | `docker run` | 12 Bicep modules + policy + Defender templates, CI, deploy workflow, runbook, load test script | + SLOs, alerts, failover drill, measured RTO/RPO and cost |
| Architecture record | None | 6 ADRs, architecture, memory design, AZ-305 map, this HLD + LLD roadmap | + ADRs per phase, contract tests, control matrix |
| Extensibility | One app calls it | REST (17 routes), MCP (7 tools), Python + TypeScript client | + Python/.NET/TS SDKs, Foundry registration, Copilot Studio/Teams kit |
| Cost | "It depends" | Cost guards, usage counters, /metrics, cost method | + measured cost per 1,000 turns at 3 profiles, FinOps dashboard |

The honest line to keep: today the repo is a **working, tested prototype with a compiled Azure stack**; the phases above are what turn it into a **platform a company can run**. Each phase closes with evidence, so the gap shrinks in public.

---

## 5. New ADRs to write (one page each, before the code)

| Phase | ADR |
| --- | --- |
| 1 | Deploy pipeline, smoke test, and rollback strategy |
| 2 | Extractor v2: model with rule fallback, schema, and shadow promotion |
| 2 | Dedupe and merge rules; why reversible merges |
| 3 | Policy engine: one tenant policy document, cached, versioned |
| 3 | Audit hash chain and WORM copy as the integrity proof |
| 4 | Distributed quota: Cosmos vs Redis, and fail-open behaviour |
| 4 | Multi-region profile: active/passive, geography limits |
| 5 | API versioning and deprecation policy |
| 6 | Evidence manifest and benchmark protocol |

---

## 6. LinkedIn launch plan v2: make the visitor feel the weight

The goal of the post is simple: a stranger lands on the repo and within **60 seconds** sees that this is a real system, not a weekend demo. The page is built for that order:

| Second | What the visitor sees | What it proves |
| --- | --- | --- |
| 0–10 | Headline "Memory for Azure AI agents." + animated globe + two buttons | The job, the audience, and a working demo one click away |
| 10–25 | Number strip: 222 tests, 6/6 eval gate, 12 Bicep modules, 7 MCP tools, 0 keys stored | Proof, not adjectives |
| 25–45 | "Why Ecosphere" cards + Azure stack row | It answers a real enterprise problem |
| 45–60 | Live demo: press **Run full demo**, watch remember → recall in a new session → supersede → forget → refuse a secret | The product works in front of the visitor |
| 60+ | Vision, README, this roadmap (HLD + LLD), ADRs | There is a plan and an architecture behind the demo |

**Launch post (day 1)** — problem, demo, proof, honesty:

> Most AI agents forget who they are talking to.
>
> I built **Ecosphere** — a governed memory layer for Microsoft Foundry. Your agent remembers each user across sessions, refuses secrets, audits every read and write, and runs inside your own Azure tenant.
>
> Watch it in one click (no Azure account needed):
> → remember a preference
> → recall it in a brand-new session with no chat history
> → a new value supersedes the old one
> → forget deletes it for good
> → a pasted password is refused and audited
>
> What is behind the demo:
> • 222 tests (99% branch coverage) and a 6-scenario eval gate in CI (stale-memory violations must stay at 0)
> • 17 API routes, 7 MCP tools, 4 memory types with TTL and review
> • 12 Bicep modules, managed identity, optional private network, API Management, Front Door
> • A phase-wise architecture roadmap with HLD and LLD for the next 6 phases
>
> Honest status: the memory core is tested and runs locally; the Azure stack compiles with 0 errors. A live `azd up` and the failover drill are the next phase, and I will publish the evidence when they run.
>
> Repo link in the first comment. What would you add to the memory model?
>
> #Azure #MicrosoftFoundry #AgenticAI #SolutionArchitect #AZ305

**Post 2 (architecture carousel, 8–10 slides):**

1. "Most AI agents forget who they are talking to."
2. The gap: chat history is not memory.
3. What Ecosphere is: memory + harness for Microsoft Foundry.
4. HLD today: the diagram from section 0.2.
5. LLD: the lifecycle state machine and the recall score formula.
6. Target HLD: the plane diagram from section 1.
7. Governance: secret refusal, audit, TTL, forget, export, policy engine.
8. The roadmap: the six phases and their exit gates.
9. Proof: 222 tests, 6/6 eval gate, 12 Bicep modules, demo in one click.
10. "Copy it, run it in your tenant. What would you add?"

**Post 3+ (build-in-public, one per phase):** each post leads with the exit gate that was met (a number, a drill result, a cost figure), shows one diagram or screenshot, and states what is still unproven. Honesty is the brand: "verified" and "not verified yet" live side by side in the README.

**Rules for every post**

- Never claim a number that is not in the repo or measured in this chat.
- Never imply a live Azure test that has not run. Say "compiles with 0 errors; live deploy is Phase 1".
- Lead with the user's problem, not with the tech list.
- One call to action: open the repo, press **Run full demo**.

---

## 7. Risks and scope guards

| Risk | Mitigation |
| --- | --- |
| Building wide instead of deep | Each phase has one exit gate; no work on a later phase starts while the current gate is open |
| Azure costs during verification | Scale to zero, serverless Cosmos, short drill windows, budget alerts, delete dev environments after evidence is captured |
| Model cost or latency creeping into the core loop | Rules and deterministic answers stay the default; models are optional seams with fallback |
| Claims drifting ahead of evidence | The README status block and this document use only the three labels; each phase's evidence lives in `docs/evidence/` |
| Console competing with the core | Console changes ship only with a user task behind them (demo, memory, audit, eval) |

---

*This roadmap is the HLD and LLD plan for the fully working prototype in this repo. It is part of the deliverable: evidence over adjectives.*
