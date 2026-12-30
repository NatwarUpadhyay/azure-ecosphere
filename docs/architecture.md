# Ecosphere — Reference Architecture

> This page is the short reference view. For the full design set at v2.0.0, start with the [architecture docs map](#design-doc-map) below or go straight to the [high-level design](architecture/hld.md), the [low-level design](architecture/lld.md), the [modern agent concepts](architecture/agent-concepts.md), and [agent interoperability and operations](agent-interop-and-ops.md).

## System context

```mermaid
flowchart LR
    U[Employee or customer] --> C[Ecosphere Console / Teams / App]
    C --> FD[Azure Front Door + WAF]
    FD --> APIM[API Management - AI Gateway]
    APIM --> AG[Foundry Agent Service]
    AG --> MM[Foundry Models + model router]
    AG --> MEM[Memory stores + Cosmos DB]
    AG --> IQ[Foundry IQ knowledge base]
    AG --> TOOLS[Tools, MCP, Functions, Logic Apps]
    APIM --> API[Ecosphere Memory API]
    API --> MEM
    AG --> OBS[App Insights + Azure Monitor]
    API --> OBS
    OBS --> EVAL[Evaluations + Agent Optimizer]
    EVAL -. improves .-> AG
    KV[Key Vault] -. secrets .-> API
    ENTRA[Microsoft Entra ID] -. identity .-> APIM
```

## Request flow (one turn)

```mermaid
sequenceDiagram
    participant U as User
    participant APIM as API Management
    participant AG as Foundry Agent Service
    participant MEM as Ecosphere Memory
    participant IQ as Foundry IQ
    participant M as Model
    U->>APIM: message + token
    APIM->>AG: authorized request, quota applied
    AG->>MEM: recall profile + facts + procedures
    MEM-->>AG: relevant memories
    AG->>IQ: permission-aware retrieval
    IQ-->>AG: grounded passages + citations
    AG->>M: prompt with context
    M-->>AG: answer or tool call
    AG->>MEM: write new facts (TTL, policy)
    AG-->>U: answer with citations
    AG->>APIM: trace, tokens, latency
```

## Deployment units

| Unit | Runs on | Scales by |
| --- | --- | --- |
| Ecosphere API | Container Apps (zone redundant) | HTTP concurrency |
| Ecosphere Console | Static Web Apps + API | CDN |
| Worker | Azure Functions (queue trigger) | Queue length |
| Agent | Foundry Agent Service (prompt or hosted) | Session demand, scale to zero |
| Memory data | Cosmos DB + memory store + Search | Partitions, RUs |
| Gateway | API Management | Units |
| Edge | Front Door | Global |

## Network and identity

- One VNet. Subnets for Container Apps infrastructure (`container-apps`, delegated
  to Microsoft.App/environments) and private endpoints (`private-endpoints`).
- Private endpoints for Foundry, Cosmos DB, Storage, Search, and Key Vault.
- No public data path. Public entry only through Front Door and APIM.
- Every service uses a managed identity (Cosmos DB, Key Vault, Storage, Foundry
  chat and embeddings, Search data reader). Key Vault stores only what cannot
  use identity (the optional admin purge token).
- Agents may call only approved outbound endpoints; egress governed by policy.
- Knowledge retrieval lives in the API: `/v1/knowledge/query` and the harness
  `knowledge` step call the Azure AI Search index with the API identity and
  return passages with citations. The OpenAPI tool spec for agents is
  `agents/knowledge-agent/ecosphere-tools.openapi.yaml`.

## Environments

| Environment | Purpose | Size |
| --- | --- | --- |
| dev | Build and test | Smallest SKUs, single region |
| stage | Eval gate and demo | Production-like, lower capacity |
| prod | Reference deployment | Zone redundant, geo-redundant storage |

All three come from the same Bicep with parameter files. `azd` picks the environment.

## Design doc map

| Document | What it answers |
| --- | --- |
| [High-level design](architecture/hld.md) | C4 context, container, and component views; run lifecycle; deployment and trust boundaries; data flow; quality attributes. |
| [Low-level design](architecture/lld.md) | ER model, module dependencies, turn and recall flows, context assembly, orchestration, checkpoints, audit chain, MCP path, approvals, eval gate, error map, gaps. |
| [Modern agent concepts](architecture/agent-concepts.md) | Which AI agent ideas are shipped, partial, proposed, or not here. |
| [Architecture swarm](architecture-swarm.md) | The 60-agent review swarm, its 30 demands (25 shipped, 5 proposed), API, and console tab. |
| [Agent interoperability and operations](agent-interop-and-ops.md) | SSE trace, idempotency keys, signed webhooks, local agent identities, A2A-shaped endpoint, and OTLP GenAI export, with limits and non-claims. |
| [Next architecture changes](architecture-next.md) | 60 proposed architecture changes with exit gates. |
| [ADR 0014](adr/0014-architecture-swarm-and-design-docs.md) | Why the architecture swarm and design-doc pack exist. |
| [ADR 0015](adr/0015-agent-interop-and-operations.md) | Why the five operation features are local-first and what is not verified. |
