# High-level design (HLD)

This page is the high-level design of Ecosphere at v2.0.0. It shows the
system as C4-style views: who uses it, what runs, which modules own each job,
how it deploys, and where the trust boundaries sit. For call-level detail, go
to the [low-level design](lld.md). For how current AI agent ideas map to the
build, go to [agent concepts](agent-concepts.md).

- [Reference architecture](../architecture.md) (short overview)
- [Low-level design](lld.md)
- [Agent concepts](agent-concepts.md)
- [Architecture swarm](../architecture-swarm.md) (60 agents that review this design)
- [ADR index](../adr/)

Status labels used on this page:

- **Local (verified):** runs in local mode and is covered by tests.
- **Azure (template only):** defined in Bicep or `azd`; a live deploy is not
  verified in this repo.
- **Proposed:** not built. No date and no promise.

## 1. C4 level 1: system context

```mermaid
flowchart LR
    user["Employee or customer"] --> console["Ecosphere console<br/>React SPA, same origin"]
    dev["Developer or agent client"] --> api["Ecosphere API<br/>FastAPI, REST + MCP"]
    console --> api

    subgraph azure["Azure reference deployment (Bicep templates)"]
        fd["Front Door + WAF"]
        apim["API Management<br/>token check, tenant headers"]
        ca["Container Apps<br/>Ecosphere API"]
        foundry["Microsoft Foundry<br/>model answers"]
        cosmos["Cosmos DB<br/>memory and audit"]
        search["Azure AI Search<br/>knowledge passages"]
        kv["Key Vault<br/>admin token only"]
        mon["Application Insights<br/>Azure Monitor"]
    end

    subgraph local["Local mode (verified)"]
        mem["In-memory store"]
        det["Deterministic answer"]
        files["Checkpoint files<br/>optional"]
    end

    api -.->|"Azure profile"| apim
    apim --> ca
    user -.->|"HTTPS"| fd
    fd --> apim
    ca --> foundry
    ca --> cosmos
    ca --> search
    ca --> kv
    ca --> mon
    api -->|"ECOSPHERE_STORE=memory"| mem
    api -->|"no model configured"| det
    api --> files
    ext["MCP clients<br/>Claude, IDE agents"] -->|"POST /mcp, eight tools"| api
    a2a["External agents over A2A"] -->|"GET agent card, POST /a2a"| api
    hooks["Webhook receivers"] -.->|"signed event delivery"| api
    otel["OTel collector or backend"] -.->|"proposed live export; local OTLP JSON only"| api
```

What this view says:

- One HTTP API serves the console, direct HTTP clients, and MCP clients. The
  MCP endpoint is the same app, not a second service.
- The console is static files from the same origin. There is no CDN and no
  third-party request (strict CSP).
- Azure boxes come from Bicep templates. Local mode needs none of them.
- The A2A-shaped card and JSON-RPC endpoint run in the same app. External A2A
  conformance is not verified.
- No agent can deploy infrastructure. Live Entra Agent ID, a real webhook
  receiver, and a live OTel collector are not verified.

## 2. C4 level 2: containers and runtime units

```mermaid
flowchart TB
    subgraph browser["Browser"]
        spa["Console SPA<br/>Landing, 9 tabs, Architecture and Agent ops tabs"]
    end

    subgraph app["Ecosphere API container (Python)"]
        routes["main.py<br/>42 HTTP paths incl. /mcp and /a2a"]
        harness["harness.py<br/>one turn, six steps"]
        orch["orchestrator.py<br/>six-agent team, hops <= 5"]
        svc["service.py<br/>remember, recall, supersede, forget"]
        ctx["context_packet.py<br/>budget, drops, hash"]
        plan["planner.py<br/>intent to plan, approvals"]
        evals["evals.py<br/>golden-set gate"]
        swarms["vc_swarm.py + arch_swarm.py<br/>critics and architecture reviewers"]
        mcp["mcp.py<br/>eight JSON-RPC tools"]
        ops["idempotency.py + webhooks.py<br/>replay guard, signed delivery"]
        a2a["a2a.py + agent_identity.py<br/>agent card, local agent tokens"]
        otel["otel.py<br/>OTLP GenAI JSON traces"]
        audit["audit.py + audit_chain.py<br/>SHA-256 hash chain"]
        check["checkpoints.py<br/>hop snapshots"]
    end

    store[("Memory store<br/>in-memory or Cosmos DB")]
    ckpt[("Checkpoint store<br/>memory or files")]
    search["Knowledge client<br/>Azure AI Search"]
    model["Answer model seam<br/>Foundry or deterministic"]
    files["Eval files<br/>evals/*.jsonl"]

    spa -->|"REST, X-Ecosphere headers"| routes
    routes --> harness --> svc
    routes --> orch
    routes --> ctx
    routes --> plan
    routes --> evals --> files
    routes --> swarms
    routes --> mcp --> svc
    routes --> ops
    routes --> a2a
    routes --> otel
    routes --> audit
    orch --> svc
    orch --> ctx
    orch --> plan
    orch --> check --> ckpt
    svc --> store
    audit --> store
    mcp --> ctx
    harness --> model
    svc --> model
    harness --> search
    mcp --> search
    plan --> audit
    evals --> audit
    swarms --> audit
```

Notes:

- The console has **ten tabs**: Agent demo, Agent team, Memory & audit,
  Cloud planner, Context, Eval gate, VC swarm, Architecture, Agent ops, and
  Learn & labs.
- The idempotency middleware wraps mutating `/v1` routes. SSE streaming and
  A2A messages call the same bounded team and record the same audit and trace
  side effects as `/v1/agents/run`.
- `service.py` is the only writer of memory items. Every module that reads or
  writes memory goes through it, so secret refusal, TTL, quota, and audit stay
  in one place.
- `planner.py` never calls a deployment API. It returns a plan and a Bicep
  parameter set. A second user approves it.
- The model and knowledge clients are optional seams. Without them, answers
  and knowledge stay deterministic or off.

## 3. C4 level 3: components inside the API

```mermaid
flowchart LR
    subgraph edge["Edge and identity"]
        headers["tenant_id, user_id<br/>header dependencies"]
        guards["CSP and security headers"]
        limits["request models<br/>Pydantic field limits"]
    end

    subgraph memory["Memory core"]
        service["MemoryService"]
        extract["extraction.py<br/>rule-based facts"]
        policy["policies.py<br/>TTL defaults"]
        emb["embeddings.py<br/>deterministic or Foundry"]
    end

    subgraph trust["Trust and proof"]
        auditlog["AuditLog"]
        chain["audit_chain.py"]
        telemetry["telemetry.py<br/>counters, limits, /metrics"]
    end

    subgraph agents["Agent layer"]
        orchestrator["AgentOrchestrator"]
        toolbox["AgentToolbox<br/>allow-lists, credentials"]
        checkpoint["CheckpointStore"]
        synthesizer["Answer synthesizer<br/>model or deterministic"]
    end

    subgraph review["Review layer"]
        vc["vc_swarm.py<br/>50 critics"]
        founder["founder_os.py<br/>50 runnable features"]
        arch["arch_swarm.py<br/>60 architecture agents"]
    end

    subgraph planning["Plan layer"]
        planner["planner.py<br/>rules, catalog, region, cost"]
        approval["second-user approval<br/>hash receipt"]
    end

    headers --> limits
    limits --> service
    limits --> orchestrator
    limits --> planner
    limits --> review
    service --> policy
    service --> extract
    service --> emb
    service --> auditlog
    service --> telemetry
    orchestrator --> toolbox
    orchestrator --> service
    orchestrator --> checkpoint
    orchestrator --> synthesizer
    orchestrator --> auditlog
    toolbox --> service
    toolbox --> auditlog
    planner --> auditlog
    approval --> planner
    approval --> auditlog
    vc --> auditlog
    arch --> auditlog
    founder --> service
    founder --> toolbox
    auditlog --> chain
    review --> telemetry
```

Dependency rule: `main.py` wires everything; modules do not import `main.py`.
`arch_swarm.py` and `vc_swarm.py` read a product snapshot and write one audit
event each, so a review never mutates memory.

## 4. Run lifecycle

A team run, a review run, and a single turn share one idea: bounded work with
an explicit end state. The team run has the richest lifecycle:

```mermaid
stateDiagram-v2
    [*] --> Created
    Created --> Running: POST /v1/agents/run
    Running --> Checkpointed: hop saved
    Checkpointed --> Running: next hop
    Running --> Completed: answer composed
    Running --> Blocked: policy refusal or route blocked
    Running --> Fallback: model error, deterministic answer kept
    Fallback --> Completed: trace marks warn
    Blocked --> Completed: refusal answer and audit event
    Running --> AwaitingApproval: plan route returns a plan
    AwaitingApproval --> Completed: plan returned, no deployment
    Completed --> [*]
    Running --> Failed: unexpected error before next save
    Failed --> Resumed: POST /v1/agents/runs/{run_id}/resume
    Resumed --> Running: load last checkpoint
```

Important limits:

- **Hops are capped** at five (`TEAM_MAX_HOPS = 5`). The run stops when the
  budget is reached.
- **A helper is depth 1 only.** A recursive helper request is refused.
- **Awaiting approval is not a pause inside the agent loop.** The team returns
  the plan. Approval happens later through `POST /v1/cloud/plan/approve` and
  needs a different user id.
- A review run (`POST /v1/vc/critique` or `POST /v1/arch/review`) is one
  synchronous call with one audit event. It has no checkpoint.

## 5. One team run, end to end

```mermaid
sequenceDiagram
    participant C as Console or client
    participant A as API
    participant P as Policy agent
    participant R as Router agent
    participant W as Worker agents
    participant M as Memory service
    participant K as Checkpoint store
    participant T as Audit chain

    C->>A: POST /v1/agents/run with message
    A->>P: secret and injection check
    P-->>A: pass or blocked
    A->>K: save policy hop
    A->>R: classify intent
    R-->>A: memory, plan, or blocked
    A->>K: save router hop
    A->>W: run memory or context and planner workers
    W->>M: remember and recall, or build plan
    M-->>W: result and audit row
    W-->>A: worker output
    A->>K: save worker hops
    A->>A: synthesize answer, model or deterministic
    A->>T: record agents.run event
    A-->>C: answer, trace, handoffs, chain state
```

Parallel fan-out: the context worker and the planner worker can run at the
same time for plan requests. The trace still shows both steps, and the hop
count stays within the budget.

## 6. Deployment topology and trust boundaries

```mermaid
flowchart TB
    subgraph internet["Zone 0: public internet"]
        u["User browser"]
        agent["External MCP client or agent"]
    end

    subgraph edgezone["Zone 1: edge"]
        fd["Front Door + WAF"]
    end

    subgraph gatewayzone["Zone 2: gateway"]
        apim["API Management<br/>validates token, injects tenant and user headers"]
    end

    subgraph compute["Zone 3: Container Apps environment, private subnet"]
        api["Ecosphere API<br/>managed identity, non-root container"]
        worker["Purge and purge-job worker<br/>optional Bicep module"]
    end

    subgraph data["Zone 4: private endpoints only"]
        cosmos[("Cosmos DB")]
        search[("Azure AI Search")]
        blob[("Storage and WORM anchor<br/>proposed for audit")]
    end

    subgraph platform["Zone 5: platform services"]
        foundry["Foundry models and embeddings"]
        kv["Key Vault"]
        mon["Azure Monitor and App Insights"]
    end

    subgraph identity["Identity"]
        entra["Microsoft Entra ID"]
    end

    u --> fd --> apim --> api
    agent --> apim
    entra -.->|"token validation"| apim
    api -->|"managed identity"| cosmos
    api --> search
    api --> foundry
    api --> blob
    api --> kv
    api --> mon
    worker --> cosmos
    api --> worker
```

Trust rules:

- **Local mode:** identity headers are trusted. `SECURITY.md` says so. Do not
  expose the API without a gateway that injects these headers.
- **Azure mode:** API Management validates the Entra ID token and injects
  `X-Ecosphere-Tenant` and `X-Ecosphere-User`. No public data path reaches
  Cosmos, Search, Foundry, or Key Vault; they use private endpoints.
- **No deployment path:** no component can run `azd` or change Azure
  resources. A human runs the approved plan.
- **Local-only in v2.0.0:** locally signed per-agent tokens, an A2A-shaped
  endpoint, and OTLP JSON export run in the API, but live Entra Agent ID,
  external A2A conformance, and a live collector are not verified.
- **Not shipped:** a WORM audit anchor, a shared multi-replica idempotency
  store, and a webhook retry queue.

## 7. Data flow and data classes

```mermaid
flowchart LR
    msg["User message"] --> guard{"Secret-like content?"}
    guard -->|"yes"| deny["422 refusal<br/>audit event, no store write"]
    guard -->|"no"| tokens["Tokenize and extract facts"]
    tokens --> items[("Memory items<br/>profile, procedure, episode, session")]
    items --> recall["Recall score<br/>keyword + semantic + type + recency + use"]
    recall --> packet["Context packet<br/>instructions, memory, knowledge, message"]
    msg --> packet
    packet --> budget{"Fits token budget?"}
    budget -->|"no"| drop["Mark item dropped with reason"]
    budget -->|"yes"| keep["Include in prompt window"]
    drop --> hash["Packet hash"]
    keep --> hash
    hash --> answer["Answer: deterministic, or model with fallback"]
    answer --> audit[("Audit hash chain<br/>per tenant and user")]
```

Data classes:

| Class | Examples | Where it lives | Control |
| --- | --- | --- | --- |
| Memory | Profile facts, procedures, episodes, sessions | Store: memory or Cosmos DB | Type TTL, per-user cap, secret refusal, forget, export |
| Audit | Action name, ids, hashes, reasons | Store: memory or Cosmos DB | SHA-256 chain per tenant and user, verify endpoint |
| Checkpoints | Route, completed hops, handoffs, partial result | Memory or JSON files | Per-user ownership, bounded count |
| Plans and approvals | Requirement, choices, region, cost, approver | Store plus audit | Second-user approval, hash receipt, never auto-runs |
| Review runs | Findings, demands, scores, focus | Response plus one audit event | Deterministic, isolated per tenant and user |
| Secrets | Admin purge token, webhook signing secret | Environment, Key Vault, or the in-memory webhook registry (shown once) | Never in memory items, never in logs, never in a webhook list response |
| Identity and replay | Local agent tokens, idempotency keys and cached responses | Process memory | Per-tenant ids, scoped short-lived tokens, 24-hour replay window |

## 8. Plan approval sequence

```mermaid
sequenceDiagram
    participant A as Agent or user
    participant API as Ecosphere API
    participant PL as planner.py
    participant AU as Audit chain
    participant B as Second user

    A->>API: POST /v1/cloud/plan with requirement
    API->>PL: rules, region guard, cost, Bicep parameters
    PL-->>API: plan, decisions, approval rule, plan_hash
    API->>AU: cloud.plan.created
    API-->>A: status proposed, approval required
    B->>API: POST /v1/cloud/plan/approve with plan_hash, decision, approver
    API->>PL: check approver is not the requester
    alt approver equals requester
        PL-->>API: denied, self-approval refused
        API->>AU: cloud.plan.approval_denied
        API-->>B: 409 or 422 with reason
    else different user
        PL-->>API: approval receipt
        API->>AU: cloud.plan.approved or rejected
        API-->>B: receipt, no deployment run
    end
```

## 9. Quality attributes and where they are proven

| Attribute | Design choice | Proof today | Gap |
| --- | --- | --- | --- |
| Bounded cost per turn | Six fixed harness steps, one model call, optional knowledge, turn limits | `tests/test_memory_service.py`, limits tests | No live cost per 1,000 turns; no rate limiter yet |
| Bounded agent loop | Hops <= 5, helper depth 1, tool allow-lists | `tests/test_orchestrator.py`, `tests/test_agent_runtime.py` | No multi-step autonomous tool loop (R14) |
| Tenant isolation | Tenant and user ids on every row and audit scope | Isolation tests across API and swarms | Header trust needs the gateway |
| Memory safety | Secret refusal, TTL, supersede, forget, export | Service and API tests, golden-set eval 6/6 | No semantic dedupe or contradiction pass yet |
| Trust evidence | Hash-chained audit, verify endpoint, approval receipts | Audit tests, tamper test | Chain is per store; no WORM anchor |
| UI confidence | 9 tabs, state kept on tab switch, 70% coverage gate | Vitest suite + browser checks | No full WCAG audit |
| Interoperability and ops | SSE trace, idempotent replay, signed webhooks, local agent tokens, A2A-shaped endpoint, OTLP JSON | `tests/test_platform.py`, 73 frontend tests | Live Entra Agent ID, external A2A conformance, real receiver, live collector |
| Operability | Health, metrics, usage, release checklist | `/healthz`, `/metrics`, `/v1/usage` | Live Azure gates are yours to run |

## 10. Where to go next

| Question | Read |
| --- | --- |
| How does each module work inside? | [Low-level design](lld.md) |
| Which modern agent concepts are real here? | [Agent concepts](agent-concepts.md) |
| What does the 60-agent architecture swarm say? | [Architecture swarm](../architecture-swarm.md) |
| How do SSE, A2A, agent identity, webhooks, and OTel export work? | [Agent interoperability and operations](../agent-interop-and-ops.md) |
| What is planned and not built? | [Architecture next](../architecture-next.md), [Roadmap](../roadmap.md) |
| Why was a decision made? | [ADR index](../adr/) |
| What is verified vs not? | [Release checklist](../release-checklist.md) |
