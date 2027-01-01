# Low-level design (LLD)

This page is the low-level design of Ecosphere at v2.0.0. It shows data
shapes, module dependencies, and call-level flows for the turn, memory,
context, multi-agent runtime, checkpoints, audit, MCP, planning, evals, and the
review swarms. Every diagram maps to code that exists in this repo. Where a
step is only proposed, the page says so.

- [High-level design](hld.md)
- [Agent concepts](agent-concepts.md)
- [Reference architecture](../architecture.md)
- [Source](https://github.com/NatwarUpadhyay/azure-ecosphere/tree/main/src/api/app)

## 1. Module dependency direction

```mermaid
flowchart TB
    main["main.py"]
    harness["harness.py"]
    service["service.py"]
    orchestrator["orchestrator.py"]
    context["context_packet.py"]
    planner["planner.py"]
    mcp["mcp.py"]
    evals["evals.py"]
    vc["vc_swarm.py"]
    arch["arch_swarm.py"]
    founder["founder_os.py"]
    idem["idempotency.py"]
    hooks["webhooks.py"]
    ident["agent_identity.py"]
    a2a["a2a.py"]
    otel["otel.py"]
    audit["audit.py"]
    chain["audit_chain.py"]
    models["models.py"]
    store["store.py / store_cosmos.py"]
    emb["embeddings.py"]
    scoped["knowledge.py, checkpoints.py, answer.py, telemetry.py"]

    main --> harness
    main --> service
    main --> orchestrator
    main --> context
    main --> planner
    main --> mcp
    main --> evals
    main --> vc
    main --> arch
    main --> founder
    main --> idem
    main --> hooks
    main --> ident
    main --> a2a
    main --> otel
    harness --> service
    harness --> context
    harness --> answer["answer.py"]
    harness --> knowledge["knowledge.py"]
    harness --> audit
    service --> models
    service --> store
    service --> emb
    service --> audit
    service --> telemetry["telemetry.py"]
    orchestrator --> service
    orchestrator --> context
    orchestrator --> planner
    orchestrator --> checkpoints["checkpoints.py"]
    orchestrator --> audit
    planner --> audit
    mcp --> service
    mcp --> harness
    mcp --> context
    mcp --> knowledge
    mcp --> planner
    vc --> founder
    vc --> snapshot["founder_os.product_snapshot"]
    arch --> snapshot
    audit --> chain
    chain --> store
    knowledge --> emb
```

Rules:

- `main.py` is the only composition root. It builds the service, stores,
  planner, and swarms, then registers routes.
- `service.py` is the only writer of memory items. Audit is written through
  `audit.py`, which delegates hashing to `audit_chain.py`.
- `vc_swarm.py` and `arch_swarm.py` are pure read-only reviewers over a
  snapshot; each records one audit event and increments telemetry counters.

## 2. API map (48 paths)

| Group | Paths | Auth input |
| --- | --- | --- |
| Health and metrics | `GET /healthz`, `GET /metrics` | none (no identity needed) |
| Memory | `POST /v1/memory/remember`, `POST /v1/memory/recall`, `POST /v1/memory/forget`, `POST /v1/memory/turn`, `GET /v1/memory/items`, `POST /v1/memory/context`, `POST /v1/memory/consolidate`, `POST /v1/memory/review`, `GET /v1/memory/export` | tenant and user headers |
| Audit | `GET /v1/memory/audit`, `GET /v1/memory/audit/verify` | tenant and user headers |
| Agent team | `GET /v1/agents/team`, `POST /v1/agents/run`, `GET /v1/agents/runs`, `POST /v1/agents/runs/{run_id}/resume`, `POST /v1/agents/tools/check` | tenant and user headers |
| Cloud planner | `POST /v1/cloud/plan`, `POST /v1/cloud/plan/approve` | tenant and user headers; approver differs |
| Learning | `GET /v1/learn`, `GET /v1/learn/progress`, `POST /v1/learn/labs/{lab_id}/run`, `POST /v1/learn/mock/start`, `POST /v1/learn/mock/{mock_id}/submit`, `POST /v1/learn/simulate` | tenant and user headers |
| Knowledge | `POST /v1/knowledge/query` | tenant and user headers |
| Usage and admin | `GET /v1/usage`, `POST /v1/admin/purge` | tenant and user headers; purge needs admin token |
| MCP | `POST /mcp` | tenant and user headers |
| Review swarms | `GET /v1/vc/swarm`, `POST /v1/vc/critique`, `GET /v1/vc/features`, `POST /v1/vc/features/{feature_id}/run`, `GET /v1/arch/swarm`, `POST /v1/arch/review` | tenant and user headers |
| Streaming and identity | `POST /v1/agents/run/stream`, `GET /v1/agents/identities`, `POST /v1/agents/identity/token`, `POST /v1/agents/identity/verify` | tenant and user headers; `Idempotency-Key` optional on non-stream `/v1` mutations |
| A2A | `GET /.well-known/agent-card.json`, `POST /a2a` | tenant and user headers on `/a2a`; card is public |
| Webhooks | `POST /v1/webhooks`, `GET /v1/webhooks`, `DELETE /v1/webhooks/{webhook_id}`, `POST /v1/webhooks/{webhook_id}/test` | tenant and user headers |
| Observability | `GET /v1/observability/genai`, `POST /v1/observability/export` | tenant and user headers |
| Evals | `POST /v1/evals/run` | none |
| Console | `GET /` (static console, outside OpenAPI) | none |

`GET /openapi.json` lists 48 paths (all rows above, including `/healthz`,
`/metrics`, `/mcp`, the A2A card, and `/a2a`). The console root `/` is
excluded from the schema.

## 3. Data model

```mermaid
erDiagram
    TENANT_USER ||--o{ MEMORY_ITEM : owns
    TENANT_USER ||--o{ AUDIT_EVENT : owns
    TENANT_USER ||--o{ CHECKPOINT : owns
    TENANT_USER ||--o{ AGENT_RUN : owns
    AGENT_RUN ||--o{ CHECKPOINT : saves
    AGENT_RUN ||--o{ HANDOFF : records
    MEMORY_ITEM ||--o{ MEMORY_AUDIT_LINK : audited_by
    AUDIT_EVENT ||--o{ MEMORY_AUDIT_LINK : references
    PLAN ||--o{ APPROVAL : requires
    PLAN ||--o{ AUDIT_EVENT : recorded_as

    TENANT_USER {
        string tenant_id PK
        string user_id PK
    }
    MEMORY_ITEM {
        string id PK
        string tenant_id
        string user_id
        string type "profile, procedure, episode, session"
        string key "optional"
        string content
        float confidence
        float importance
        string review_state
        datetime expires_at "optional"
        datetime updated_at
        datetime last_used_at "optional"
        int use_count
        list entities
        list content_vector "optional"
        list superseded_by "optional"
    }
    AUDIT_EVENT {
        string id PK
        string tenant_id
        string user_id
        string event
        string previous_hash
        string hash
        datetime created_at
        json detail "ids and reasons, never secrets"
    }
    AGENT_RUN {
        string run_id PK
        string tenant_id
        string user_id
        string route "memory, plan, blocked"
        int hops
        string answer_source "deterministic or model"
        json agents
        json handoffs
        string audit_chain_head
    }
    CHECKPOINT {
        string run_id PK
        string tenant_id
        string user_id
        string status
        string route
        list done_agents
        int hops_left
        json partial_result
    }
    PLAN {
        string plan_hash PK
        string tenant_id
        string user_id
        string status "proposed, approved, rejected"
        string region
        json decisions
        string bicep_parameters
    }
    APPROVAL {
        string plan_hash FK
        string approver
        string decision "approve or reject"
        string reason
        datetime decided_at
    }
```

Key rules from `store.py` and `store_cosmos.py`:

- Partition key is tenant plus user. Every query filters both.
- Active items are those with `status = active` and `expires_at` empty or in
  the future.
- A superseded item keeps its row with `superseded_by` pointing to the newer
  item. It is not returned by recall.
- Audit events form one chain per tenant and user. Each hash covers the
  previous hash plus the canonical event body.

## 4. One turn: call-level sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant API as /v1/memory/turn
    participant H as harness.run_turn
    participant G as Guardrail
    participant X as Extractor
    participant S as MemoryService
    participant P as Context packet
    participant K as Knowledge
    participant M as Answer seam
    participant A as Audit and telemetry

    C->>API: message, session_id, optional include_context
    API->>H: run_turn
    H->>G: looks_sensitive(message)
    alt secret-like content
        G-->>H: refused
        H->>A: memory.secret_refused
        H-->>C: 422, no model call, no store write
    else clean
        H->>X: extract facts
        X-->>H: candidate items
        H->>S: remember with TTL and supersede
        S->>A: memory.remembered
        H->>S: recall(query, limit)
        S-->>H: scored hits, use counts updated
        H->>P: assemble context packet with budget
        P-->>H: included and dropped items, hash
        opt knowledge configured
            H->>K: query with budget left
            K-->>H: passages or empty on failure
        end
        H->>M: messages and answer mode
        alt model configured and ok
            M-->>H: answer_source model
        else no model or call failed
            M-->>H: deterministic answer, fallback counted
        end
        H->>A: memory.turn and counters
        H-->>C: answer, trace, recalled items, context
    end
```

## 5. Recall scoring and ranking

Score formula in `MemoryService._score` (unchanged in v2.0.0):

```text
score = 0.12
      + 0.33 * keyword_score        # query tokens matched / query tokens
      + 0.22 * semantic_score       # cosine of query and item vectors
      + 0.15 if type == profile     # profile context is retrieved by default
      + 0.10 if an entity matches a query token
      + 0.10 * confidence
      + 0.10 * 0.5 ** (age_days / 30)   # recency half-life is 30 days
      + min(0.05, use_count * 0.01)
```

```mermaid
flowchart TB
    q["Query text"] --> tok["tokenize(query)"]
    q --> vec["query vector<br/>model embedder or deterministic"]
    tok --> cand{"Embedder configured?"}
    vec --> cand
    cand -->|"yes"| vs["store.search_vector<br/>limit = max(limit*4, 25)"]
    cand -->|"no"| all["store.list_for_user"]
    vs --> merge["Add profile items and items without a stored vector"]
    vs -. "vector error" .-> fall["audit memory.recall.vector_failed<br/>fall back to list_for_user"]
    merge --> active["Filter active items: not expired, not superseded"]
    all --> active
    fall --> active
    active --> typef{"types filter set?"}
    typef -->|"yes"| filter["Keep allowed types only"]
    typef -->|"no"| score
    filter --> score["Compute score per item"]
    score --> sort["Sort by score desc, then updated_at desc"]
    sort --> top["Take top limit, default 5"]
    top --> consume{"consume is true?"}
    consume -->|"yes"| use["Update last_used_at and use_count<br/>write memory.recall audit and recalls counter"]
    consume -->|"no"| preview["Preview only: no writes, no counters"]
    use --> out["Return RecallHit list"]
    preview --> out
```

Why these weights: keyword and semantic match dominate, profile memory is
always a strong candidate, and use count can add at most 0.05 so popular
memory cannot drown a better match.

## 6. Context packet assembly

```mermaid
flowchart TB
    start["build_context_packet"] --> budget["Clamp budget_tokens, default 1024"]
    budget --> sys["1. System instructions<br/>always included"]
    sys --> mem["2. Memory items sorted by score"]
    mem --> loop1{"Each item fits remaining budget?"}
    loop1 -->|"yes"| inc["status included<br/>append rendered memory line"]
    loop1 -->|"no"| drop1["status dropped<br/>reason outside token budget"]
    inc --> kloop
    drop1 --> kloop
    kloop{"Knowledge passages present?"} -->|"yes"| kloop2{"Each passage fits?"}
    kloop -->|"no"| msg["4. User message"]
    kloop2 -->|"yes"| kinc["include with citation id"]
    kloop2 -->|"no"| kdrop["status dropped"]
    kinc --> msg
    kdrop --> msg
    msg --> note["Always include user message<br/>even if it pushes past the budget"]
    note --> hash["Canonical hash of sections,<br/>dropped ids, budget, and message"]
    hash --> out["Return packet: sections, token_budget,<br/>dropped list, context_hash, read_only"]
```

- Token count is an estimate: roughly four characters per token in local
  mode. A real tokenizer is proposal N19.
- The preview endpoint and the Context tab pass `consume=False` when they only
  inspect memory, so scores and audit counters do not change.
- `context_hash` changes when the budget or included items change. Tests cover
  this.

## 7. Multi-agent orchestrator

```mermaid
sequenceDiagram
    participant C as Client
    participant O as AgentOrchestrator
    participant T as AgentToolbox
    participant P as Policy
    participant R as Router
    participant W as Workers
    participant CK as CheckpointStore
    participant A as Audit

    C->>O: message, fanout, helper_depth, run_id
    O->>CK: load checkpoint if resuming
    O->>P: secret_guard
    P-->>O: clean or blocked
    O->>CK: save hop 1
    O->>R: intent_router
    R-->>O: memory, plan, or blocked
    O->>CK: save hop 2
    alt route memory
        O->>W: memory agent calls run_turn
    else route plan
        par parallel fan-out when enabled
            O->>W: context agent
        and
            O->>W: planner agent builds plan
        end
    else route blocked
        O->>W: skip workers, refusal answer
    end
    W->>T: call tool inside allow-list
    T-->>W: result or ToolNotAllowedError
    O->>CK: save worker hops
    O->>W: synthesizer composes answer
    O->>A: agents.run, hops, route, chain head
    O-->>C: result, agents trace, handoffs, checkpoints
```

### Routing rules (`_route_for`)

```mermaid
flowchart LR
    m["Message"] --> b{"Secret or injection flagged?"}
    b -->|"yes"| blocked["route = blocked<br/>refusal answer, workers skipped"]
    b -->|"no"| p{"Looks like a deployment plan?"}
    p -->|"yes"| plan["route = plan<br/>context and planner workers"]
    p -->|"no"| memory["route = memory<br/>memory worker runs a turn"]
```

### Agent roster and tool allow-lists

| Agent | Tool allow-list | Credential scope | Role |
| --- | --- | --- | --- |
| Policy | `secret_guard` | `policy:guardrail` | Refuses secret-like input and injection phrases |
| Router | `intent_router` | `router:classify-only` | Chooses memory, plan, or blocked |
| Memory | `run_turn` | `memory:read-write` | Remembers and recalls for memory route |
| Context | `preview_context` | `memory:read-only` | Builds a context packet preview |
| Planner | `build_plan` | `planner:propose-only` | Builds a plan; never deploys |
| Synthesizer | `compose_answer` | `answer:compose` | Composes the final answer, model or deterministic |

- `AgentToolbox.call` raises `ToolNotAllowedError` for a tool outside the
  allow-list, writes `agents.tool_denied`, and increments `tool_denials`.
- A context agent that asks for `build_plan` is denied. Tests prove this.
- One helper of depth 1 is allowed. A request to recurse deeper is refused.

## 8. Checkpoint save and resume

```mermaid
sequenceDiagram
    participant C as Client
    participant O as Orchestrator
    participant CK as Checkpoint store
    participant A as Audit

    C->>O: POST /v1/agents/run
    loop each hop
        O->>CK: save run_id, status running, route, done, handoffs, partial result
    end
    Note over O,CK: Process crash or client disconnect here
    C->>O: POST /v1/agents/runs/{run_id}/resume
    O->>CK: load by run_id and tenant/user
    alt checkpoint missing or owned by another user
        CK-->>O: not found
        O-->>C: 404
    else found
        CK-->>O: done agents, route, handoffs, hops_left
        O->>A: agents.resumed
        O->>O: skip completed hops and continue
        O->>CK: save final status completed
        O-->>C: result with resumed true and same handoffs
    end
```

- In-memory store is the default. Set `ECOSPHERE_CHECKPOINT_DIR` to keep JSON
  checkpoints across API restarts.
- The checkpoint count is bounded per user (`MAX_CHECKPOINTS_PER_USER`).
- An `Idempotency-Key` header on `POST /v1/agents/run` replays the stored
  response, so a resumed or retried client does not start a second run. The
  guard is a single-process table; a shared store is needed for replicas.

## 9. Audit hash chain

```mermaid
flowchart LR
    event["Action to record<br/>event name, tenant, user,<br/>detail without secrets"] --> canon["Canonical JSON<br/>sorted keys"]
    canon --> prev["Read previous hash<br/>for tenant + user scope"]
    prev --> h["SHA-256(previous_hash + canonical event)"]
    h --> row["Append audit row:<br/>id, event, detail, previous_hash, hash,<br/>created_at, sequence"]
    row --> verify["GET /v1/memory/audit/verify"]
    verify --> walk["Walk rows in order for scope"]
    walk --> r{"Recomputed hash equals stored hash?"}
    r -->|"yes"| valid["valid: true, events, head"]
    r -->|"no"| bad["valid: false, first broken id"]
```

- Scope is tenant plus user, so one user cannot read or break another chain.
- The chain is tamper-evident, not tamper-proof: someone who can rewrite the
  whole store can rewrite the chain. A WORM anchor is proposal R5/N39.
- Secret-like values are refused before they reach memory or audit.

## 10. MCP tool call path

```mermaid
sequenceDiagram
    participant M as MCP client
    participant API as POST /mcp
    participant V as Schema validator
    participant T as AgentToolbox or service
    participant A as Audit and telemetry

    M->>API: JSON-RPC initialize or tools/list or tools/call
    API->>V: parse method and params
    alt unknown method or bad params
        V-->>M: JSON-RPC error with safe message
    else tools/list
        V-->>M: eight tool schemas with read-only annotations
    else tools/call
        V->>T: dispatch tool by name
        alt tool is plan_deployment
            T-->>V: plan only, no deployment
        else allowed memory or knowledge tool
            T->>A: audit row and mcp_calls counter
            T-->>V: result
        else unknown field or invalid input
            V-->>M: error result, isError true
        end
        V-->>M: result content
    end
```

Eight tools: `remember`, `recall`, `forget`, `list_memories`, `chat_turn`,
`query_knowledge`, `review_memory`, `plan_deployment`. Each tool uses the same
memory service and guardrails as HTTP routes. `plan_deployment` is annotated
read-only and returns a plan.

## 11. Plan approval state machine

```mermaid
stateDiagram-v2
    [*] --> Proposed: POST /v1/cloud/plan
    Proposed --> Approved: second user approves
    Proposed --> Rejected: second user rejects
    Proposed --> Denied: requester tries to approve own plan
    Denied --> Proposed: still needs a different approver
    Approved --> [*]: receipt written to audit
    Rejected --> [*]: reason written to audit
```

- `POST /v1/cloud/plan/approve` takes `plan_hash`, `approver`, `decision`, and
  `reason`.
- Self-approval is refused and audited as a denial.
- Approval returns a receipt. No code path runs `azd` or changes Azure.
- Plans include a residency check and a cost estimate with assumptions.

## 12. Eval gate flow

```mermaid
flowchart TB
    ci["CI or POST /v1/evals/run"] --> mem["evals/run_evals.py<br/>evals/golden-set.jsonl + thresholds.json"]
    ci --> plan["evals/run_planner_evals.py<br/>evals/planner-golden-set.jsonl"]
    mem --> run1["Run each scenario on a fresh memory store"]
    run1 --> score["Compute recall_accuracy and stale_violations"]
    score --> gate{"accuracy >= min and stale <= max?"}
    gate -->|"yes"| pass1["Gate PASS, exit 0"]
    gate -->|"no"| fail1["Gate FAIL, exit 1"]
    plan --> run2["Run each planner scenario"]
    run2 --> check["Check region, compute, storage, flags, refusals"]
    check --> gate2{"All expected outcomes match?"}
    gate2 -->|"yes"| pass2["PASS 12/12, exit 0"]
    gate2 -->|"no"| fail2["FAIL, exit 1"]
    fail1 --> ci
    fail2 --> ci
    pass1 --> ci
    pass2 --> ci
```

- Memory gate: 6 scenarios, recall accuracy floor 0.9, stale violations max 0.
- Planner gate: 12 scenarios.
- Both are deterministic and need no model. There is no LLM-as-judge rubric
  gate yet. That is proposal A28 (N59/R10).
- CI runs both gates on every push.

## 13. Review swarm call flow (VC and architecture)

```mermaid
flowchart TB
    call["POST /v1/vc/critique or POST /v1/arch/review<br/>body: focus up to 200 chars"] --> snap["product_snapshot(ctx)<br/>items, audit, counters, routes, tests, features, ADRs"]
    snap --> loop["For each agent in the fixed roster"]
    loop --> match{"focus tokens match agent text?"}
    match -->|"yes"| boost["weight = severity x conviction x 1.5"]
    match -->|"no"| plain["weight = severity x conviction"]
    boost --> vote["Add weight to each demanded item id"]
    plain --> vote
    vote --> rank["Sort demands by score, then demand count, then id"]
    rank --> audit["One audit event:<br/>vc.swarm.run or arch.swarm.run"]
    audit --> count["Counters:<br/>vc_swarm_runs/vc_critic_reviews or<br/>arch_swarm_runs/arch_agent_reviews"]
    count --> out["Return verdict, reviews,<br/>ranked demands, footprint snapshot"]
```

- VC swarm: 50 critics, 50 feature demands `V01`–`V50`.
- Architecture swarm: 60 agents across 12 disciplines, 30 demands `A01`–`A30`
  (25 shipped in v2.0.0 docs/code, 5 proposed).
- Both swarms are deterministic, free, testable, and isolated per tenant and
  user. A real model could later rewrite the wording; scores stay stable.

## 14. Interoperability and operations flows (v2.0.0)

```mermaid
sequenceDiagram
    participant C as Client
    participant API as /v1/agents/run/stream
    participant W as Worker thread
    participant O as AgentOrchestrator
    participant Q as Queue
    C->>API: POST AgentRunRequest
    API-->>C: SSE run.started run_id
    API->>W: start thread
    W->>O: run_team on_step callback
    loop each hop
        O->>Q: put step
        API-->>C: SSE agent.step
    end
    O-->>W: result
    W->>Q: put done
    API-->>C: SSE run.completed result
```

```mermaid
flowchart TB
    call["POST /v1/* mutating request<br/>Idempotency-Key present"] --> read["Read body, hash method + path + body"]
    read --> look{"Key exists for tenant, user, route?"}
    look -->|"no, not in flight"| run["Run handler once"]
    run --> ok{"2xx?"}
    ok -->|"yes"| store["Store response for 24h"]
    ok -->|"no"| drop["Do not cache"]
    look -->|"same body hash"| replay["Replay stored status and body<br/>Idempotent-Replayed: true"]
    look -->|"different hash"| conflict["409 body conflict"]
    look -->|"in flight"| busy["409 still in progress"]
```

```mermaid
sequenceDiagram
    participant API as Route handler
    participant H as WebhookRegistry
    participant R as Receiver
    API->>H: dispatch event and data
    H->>H: build body, timestamp, HMAC-SHA256
    H->>R: POST with X-Ecosphere-Signature
    R-->>H: status or error
    H->>H: update last_delivery
    H-->>API: delivery result, never raises to caller
```

```mermaid
flowchart TB
    ex["External agent"] --> card["GET /.well-known/agent-card.json"]
    ex --> rpc["POST /a2a JSON-RPC"]
    rpc --> send["message/send"]
    rpc --> stream["message/stream"]
    rpc --> get["tasks/get"]
    send --> team["execute_team"]
    stream --> team
    team --> ck["Checkpoint store"]
    get --> ck
    team --> trace["TraceStore OTLP spans"]
    team --> hooks["signed agents.run webhooks"]
```

```mermaid
sequenceDiagram
    participant C as Client
    participant API as /v1/agents/identity
    participant S as AgentIdentityService
    C->>API: POST token for agent
    API->>S: issue HS256 claims
    S-->>API: token with blueprints and scope
    API-->>C: token and expiry
    C->>API: POST verify token
    API->>S: verify signature, time, tenant, user, subject
    S-->>API: valid or reason
    API-->>C: claims or rejection
```

## 15. Error and status map

| Status | Where | Meaning |
| --- | --- | --- |
| 400 | Invalid memory request, bad Idempotency-Key, bad webhook URL, or A2A parse error | Missing or invalid fields |
| 404 | Unknown feature, run, checkpoint, webhook, or agent | Not found or not owned by caller |
| 409 | Idempotency body conflict or in-flight duplicate | Same key, different body or concurrent call |
| 409 | Planner approval conflict | Plan already decided or self-approval refused |
| 422 | Missing identity headers, secret-like content, injection phrase, focus over 200 chars | Request rejected and audited where relevant |
| 429 | Daily turn limit or item cap | Quota reached; retry after reset or cap change |
| 503 | Eval files missing | Configure `ECOSPHERE_EVALS_DIR` |

## 16. Known low-level gaps

- Idempotency keys and webhook registrations live in one process with fixed
  caps (500 keys, three webhooks per user). A shared store is needed for
  replicas; webhooks have one attempt and no retry queue.
- No rate limiter; turn limit and item cap only (N30).
- No pagination cursor on audit or items (N32).
- No real tokenizer; chars/4 estimate only (N19).
- No vector index in local mode; cosine over stored items only.
- Checkpoint resume is in-process for the in-memory store; file store is
  needed to survive a restart.
- Identity headers are trusted unless API Management is in front.
- Local agent tokens are HS256 with a process secret, not Entra-issued tokens.
  Live Entra Agent ID provisioning and Graph checks are not implemented.
- A2A is a working subset: no push notification config, no task cancel, no
  external conformance run. SSE streams are not resumable.
- OTLP export is tested with a stub transport; a live collector and Azure
  Monitor export are not verified.
