# Modern AI agent concepts — what is real in Ecosphere

This page maps the ideas people mean when they say "AI agents" to this
repository at v1.9.0. Each row has an honest status:

| Status | Meaning |
| --- | --- |
| **Shipped** | Code exists in this repo and tests cover it. |
| **Partial** | A smaller version exists; the row names what is missing. |
| **Proposed** | Not built. Listed in [architecture-next.md](../architecture-next.md) or the roadmap. No date. |
| **Not here** | Not a goal for this release. Do not claim it. |

Related: [High-level design](hld.md), [Low-level design](lld.md), [Agent
harness](../agent-harness.md), [Context engineering](../context-engineering.md),
[Memory design](../memory-design.md), [MCP guide](../mcp.md).

## 1. The agent stack, one picture

```mermaid
flowchart TB
    subgraph goals["1. Goals and policy"]
        task["User task"] --> policy["Guardrails:<br/>secret refusal, injection refusal,<br/>tool allow-lists, second-user approval"]
    end

    subgraph harness["2. Agent harness (shipped, bounded)"]
        loop["Bounded loop:<br/>policy -> router -> workers -> synthesis"]
        budget["Step and hop limits:<br/>6 harness steps, 5 team hops,<br/>depth-1 helper"]
        state["Run state:<br/>trace, checkpoints, resume"]
    end

    subgraph iolayer["3. Model and tool I/O"]
        model["Answer seam:<br/>Foundry model or deterministic fallback"]
        tools["Tools:<br/>8 MCP tools, agent tool allow-lists"]
        mcp["Protocols:<br/>MCP over HTTP JSON-RPC (shipped)<br/>A2A (proposed)"]
    end

    subgraph memory["4. Memory and knowledge"]
        mem["Typed memory:<br/>profile, procedure, episode, session"]
        ctx["Context packet:<br/>budget, drops, hash"]
        rag["Knowledge retrieval:<br/>Azure AI Search passages + citations"]
    end

    subgraph proof["5. Proof and operations"]
        evals["Evals:<br/>memory 6/6, planner 12/12"]
        audit["Audit hash chain"]
        obs["Telemetry and counters:<br/>OTel GenAI export proposed"]
    end

    task --> loop
    policy --> loop
    loop --> budget --> model
    loop --> tools --> mcp
    loop --> mem --> ctx --> model
    ctx --> rag --> model
    loop --> state --> audit
    model --> evals
    audit --> obs
```

## 2. Concepts that are shipped

### 2.1 Agent harness

The **harness** (or scaffold) is all the software around the model that
assembles context, runs steps, enforces limits, and stops the run. Ecosphere's
harness is `app/harness.py` (`run_turn`): a fixed six-step turn —
receive, extract, remember, recall, knowledge, answer. The model is called at
most once. There is no unbounded loop.

### 2.2 Bounded tool use and Model Context Protocol (MCP)

**MCP** is an open protocol, introduced by Anthropic in late 2024, for an
application to expose tools and data to a model or agent over JSON-RPC.
Ecosphere exposes `POST /mcp` with eight tools: `remember`, `recall`,
`forget`, `list_memories`, `chat_turn`, `query_knowledge`, `review_memory`,
and `plan_deployment`. Tool inputs are validated, unexpected fields are
rejected, and the planner tool is read-only. The HTTP API and MCP share the
same service and guardrails.

**Partial:** the model does not run a multi-step tool-calling loop here. The
agent harness never asks the model "call a tool, read the result, call another
tool". That is roadmap item R14 and is marked proposed.

### 2.3 Sub-agents, handoffs, and a supervisor pattern

Ecosphere ships a six-agent team in `app/orchestrator.py`: policy, router,
memory, context, planner, and synthesizer. Each hop records a handoff summary
for the next agent. The run has a hop cap of five, an optional depth-1 helper,
per-agent tool allow-lists, and per-agent credential scopes. That is a
**supervisor / pipeline hybrid**, deterministic by default. An optional Foundry
model writes the final answer and falls back to the deterministic answer on
failure. This is close to the "supervisor + workers" pattern used by current
agent frameworks, with one difference: the routing and handoffs are rules, not
a model's free choice.

### 2.4 Memory types

A **memory layer** keeps facts across sessions. Ecosphere has four typed
stores with defaults:

| Type | Default TTL | Use |
| --- | --- | --- |
| `profile` | 180 days | Durable user facts (currency, language) |
| `procedure` | none; versioned | How-to knowledge the user taught |
| `episode` | 30 days | A dated event |
| `session` | 1 day | Short-lived working context |

Shipped controls: keyed supersede, TTL expiry, consolidate, review, forget,
forget-all, export, per-user cap, and secret refusal. Recall combines keyword
match, semantic similarity, type bias (profile), entity match, confidence,
recency, and use count.

**Partial:** no episodic session summaries (N23) and no contradiction
detection for unkeyed facts (N22). "Working memory" is the session and context
packet, not a separate store.

### 2.5 Context engineering

**Context engineering** is deciding what enters the model window, in what
order, under what budget. `app/context_packet.py` builds a packet with system
instructions, recalled memory, knowledge passages, and the user message,
under a token budget (default 1024). Items that do not fit are listed as
dropped with a reason. The packet has a canonical hash, and the preview is
read-only.

**Partial:** token counts use an estimate (about four characters per token).
A real tokenizer (N19) and a prompt-cache-friendly stable prefix (N27) are
proposed.

### 2.6 Retrieval-augmented generation (RAG)

**RAG** means retrieving external passages and putting them in the prompt so
the answer is grounded. `app/knowledge.py` queries an Azure AI Search index
with the API's managed identity and returns passages with citations; the
knowledge step uses whatever budget remains. In local mode, knowledge is off
and the deterministic answer says so.

**Not shipped:** GraphRAG, agentic retrieval planners, and a local vector
index. Vector candidates come from Cosmos DB vector search when a model
embedder is configured; otherwise local scoring uses deterministic embeddings
over stored items.

### 2.7 Evals and eval-driven development

Two golden-set gates run in CI: the memory gate (6 scenarios, recall accuracy
floor 0.9, stale violations max 0) and the planner gate (12 scenarios). They
are deterministic and need no model.

**Partial:** there is no LLM-as-judge rubric gate and no live-model quality
measurement. That is proposal A28 (N59/R10). Swarm reviews are deterministic
criticism engines, not eval scores of a model.

### 2.8 Guardrails and human-in-the-loop (HITL)

Shipped guardrails: secret-like content is refused with 422 and an audit row
before any store write or model call; plan requests with injection phrases are
refused; agents may call only allow-listed tools; a denied call is audited and
counted; plans need a second user to approve, and self-approval is denied and
audited. No component can run `azd` or change infrastructure.

**Not shipped:** a separate guardrail model or classifier, content-moderation
service, and automatic PII redaction in the live request path (redaction
exists only as a runnable founder feature V13).

### 2.9 Observability and tracing

Shipped: every turn and team run returns a step trace; audit events form a
per-tenant, per-user SHA-256 hash chain with a verify endpoint; usage counters
and `/metrics` expose counts; `/healthz` reports store, answer mode, knowledge
status, checkpoint mode, and version.

**Proposed:** export to OpenTelemetry GenAI semantic conventions (A24) and a
cost dashboard. Traces today are local records, not OTLP spans.

### 2.10 Durable execution and checkpoints

Every team hop saves a checkpoint (route, completed agents, handoffs, partial
result). A failed or interrupted run resumes from the last saved hop with the
same handoffs, via `POST /v1/agents/runs/{run_id}/resume`. Set
`ECOSPHERE_CHECKPOINT_DIR` to keep checkpoints across restarts.

**Not shipped:** idempotency keys (N29), streaming traces over SSE (A30/N16),
and bounded retries with a dead-letter path (N15).

### 2.11 Plan-and-execute, with a human gate

**Plan-and-execute** separates planning from acting. Ecosphere's planner turns
a plain-English requirement into a deployment plan, decision cards, a region
check, a cost estimate, and Bicep parameter values. Execution is deliberately
left to a human: a second user must approve, and the approval is a receipt in
the audit chain. This is the "plan first, approve, then act" pattern used in
current cloud-agent products. There is no autonomous execution.

### 2.12 Agent-readable repository (AGENTS.md and llms.txt)

Current coding agents read repository instruction files. Ecosphere ships
`AGENTS.md`, `CLAUDE.md`, `llms.txt`, two Agent Skills, and MCP client
configs, checked by tests. That makes the repo itself agent-readable.

## 3. Recent concepts that are NOT shipped

These are real ideas in the field. They are not implemented here. Some have a
proposal ID; none has a date.

| Concept | What it means | Status here |
| --- | --- | --- |
| **ReAct loop** | Model reasons, calls a tool, reads the result, repeats until done | **Proposed** (R14). Current harness is fixed-step and calls the model at most once. |
| **Autonomous multi-step tool loop** | Agent decides its own tool sequence | **Not here.** Tool allow-lists exist, but no model-driven loop. |
| **A2A (Agent2Agent) protocol** | Open protocol announced by Google in April 2025 and donated to the Linux Foundation in June 2025 for agents to delegate to each other | **Proposed** (A25). No agent card, no A2A endpoint. |
| **Entra Agent ID** | Microsoft Entra identity objects for AI agents, announced in late 2025, so each agent has its own identity token and policy | **Proposed** (A26). Today: service managed identity plus header-trust tenant and user. |
| **OpenTelemetry GenAI semantic conventions** | Standard span and attribute names for model calls and agent steps | **Proposed** (A24). Today: local traces, audit rows, counters. |
| **LLM-as-judge / rubric evals** | A model grades outputs against a rubric | **Proposed** (A28/N59). Today: deterministic golden sets. |
| **Episodic summarisation** | Summarise a whole session into one memory item | **Proposed** (N23). Today: session and episode types exist without automatic summarisation. |
| **Semantic dedupe and contradiction detection** | Merge near-duplicates, flag conflicting facts | **Proposed** (N20, N22). Today: keyed supersede only. |
| **Prompt caching / context caching** | Reuse a stable prompt prefix to cut cost and latency | **Proposed** (N27). Today: no stable-prefix marker. |
| **Agent registry and versioned roster** | Load agents, tools, and prompts from versioned config | **Proposed** (N11). Today: Python constants. |
| **Streaming run trace (SSE)** | Push each hop to the client as it happens | **Proposed** (N16). Today: response returns at the end. |
| **Idempotency keys and signed webhooks** | Safe retries and event push to other systems | **Proposed** (N29, N33). |
| **Sandboxed code execution** | Agent writes and runs code in an isolated sandbox | **Not here.** No code tool exists. |
| **Computer use** | Agent controls a browser or desktop | **Not here.** |
| **Model router in the local API** | Pick a model per request by cost or quality | **Partial (Azure design).** The reference architecture names Foundry model router; local code has a single answer seam. |
| **Memory server as a hosted control plane** | Multi-tenant hosted memory service | **Proposed** (R19). Local and self-hosted only today. |

## 4. Protocol and standards status table

| Standard or protocol | What it covers | Status in v1.9.0 | Evidence |
| --- | --- | --- | --- |
| MCP | Tool and data exposure over JSON-RPC | **Shipped** (server side, 8 tools, HTTP POST `/mcp`) | `app/mcp.py`, `tests/test_mcp.py` |
| AGENTS.md convention | Repo instructions for coding agents | **Shipped** | `AGENTS.md`, `CLAUDE.md`, `llms.txt`, `tests/test_discoverability.py` |
| OpenAPI | Tool and API schemas | **Shipped** | `agents/knowledge-agent/ecosphere-tools.openapi.yaml`, `/openapi.json` |
| A2A | Agent-to-agent delegation and agent cards | **Proposed** | A25 |
| Entra Agent ID | Per-agent identity and tokens | **Proposed** | A26 |
| OpenTelemetry GenAI semantic conventions | Standard telemetry for models and agents | **Proposed** | A24 |
| OAuth 2.0 / OIDC via API Management | User token validation at the gateway | **Azure template only** | `infra/bicep/`, `SECURITY.md` |
| SLSA provenance / SBOM | Signed release supply chain | **Proposed** | N60 |

## 5. What a reviewer should not assume

- That a model is required. Local mode is deterministic by default.
- That the agent calls tools in a loop. It does not; the tool calls are fixed
  to the agent role and bounded by allow-lists.
- That the planner deploys anything. It returns a plan and a receipt; a human
  runs the deployment.
- That A2A, agent identity tokens, or OTel export exist. They are proposals.
- That cloud cost, failover, live Search/Cosmos, or Foundry calls are proven.
  They are not verified in this repo. See
  [release-checklist.md](../release-checklist.md).

## 6. Where each idea lives in code

| Idea | Primary file |
| --- | --- |
| Harness loop | `src/api/app/harness.py` |
| Agent team and handoffs | `src/api/app/orchestrator.py` |
| Tool allow-lists | `src/api/app/orchestrator.py` (`AgentToolbox`) |
| Memory lifecycle | `src/api/app/service.py` |
| Recall scoring | `src/api/app/service.py` (`_score`) |
| TTL defaults | `src/api/app/policies.py` |
| Context packet | `src/api/app/context_packet.py` |
| MCP server | `src/api/app/mcp.py` |
| Planner and approval | `src/api/app/planner.py` |
| Audit hash chain | `src/api/app/audit_chain.py` |
| Checkpoints | `src/api/app/checkpoints.py` |
| Evals | `src/api/app/evals.py`, `evals/` |
| VC swarm | `src/api/app/vc_swarm.py` |
| Architecture swarm | `src/api/app/arch_swarm.py` |
