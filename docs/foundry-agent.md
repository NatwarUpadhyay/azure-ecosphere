# 🤖 Foundry agent, embeddings, and knowledge

This page shows how the pieces fit together for Microsoft Foundry:

| Piece | Where it runs | State |
| --- | --- | --- |
| Memory API tools (`recall_memory`, `remember_memory`, `forget_memory`, `chat_turn`, `query_knowledge`) | Memory API on Container Apps | ✅ Code + OpenAPI tool spec in this repo |
| Embeddings (`text-embedding-3-small`) + vector recall | Memory API → Foundry embedding deployment | ✅ Code + Bicep deployment + tests (model call covered with a fake transport) |
| Knowledge retrieval with citations | Memory API → Azure AI Search index | ✅ Code + Bicep search service + tests (search call covered with a fake transport) |
| Agent registration in Foundry Agent Service | Your Foundry project | 🧭 Portal / CLI step (below); not verified live |
| Copilot Studio / Teams channel, Microsoft 365 Copilot | Your tenant | 🧭 Portal step (below); not verified live |

## 1. Deploy

```bash
azd up
# or: az deployment group create --resource-group <rg> --template-file infra/bicep/main.bicep \
#       --parameters infra/bicep/params/dev.bicepparam
```

The deployment sets these environment variables on the API container:

| Variable | Comes from |
| --- | --- |
| `ECOSPHERE_FOUNDRY_ENDPOINT` | Foundry account output |
| `ECOSPHERE_FOUNDRY_DEPLOYMENT` | `chatModelName` (default `gpt-4o-mini`) |
| `ECOSPHERE_FOUNDRY_EMBEDDING_DEPLOYMENT` | `embeddingModelName` (default `text-embedding-3-small`) |
| `ECOSPHERE_EMBEDDING_MODE` | `embeddingMode` (default `auto`) |
| `ECOSPHERE_KNOWLEDGE_ENDPOINT` | Azure AI Search endpoint when `deploySearch = true` |
| `ECOSPHERE_KNOWLEDGE_INDEX` | `knowledgeIndex` (default `ecosphere-policies`) |

## 2. Embeddings and semantic recall

- On `remember`, the API calls the Foundry embedding deployment and stores the
  vector in `content_vector` (1536 floats). The Cosmos DB container has a vector
  index policy on that path.
- On `recall`, the API embeds the query and blends keyword overlap with cosine
  similarity of the stored vector.
- With no Foundry endpoint (local mode, CI), recall uses a deterministic local
  embedder (hashed tokens and trigrams). It costs nothing and needs no network.
- If the embedding call fails, the item is still stored, `content_vector` stays
  empty, and an audit event `memory.embedding.failed` is written. Recall keeps
  working with keyword scoring.
- Set `ECOSPHERE_EMBEDDING_MODE=off` to disable embedding calls.

When a Foundry embedding deployment is set (in Azure), recall first asks the
store for vector-search candidates: Cosmos DB runs `VectorDistance` on
`/content_vector` (`SELECT TOP n ... ORDER BY VectorDistance(...)`), and the
local store ranks by cosine. Recall then blends keyword, entity, confidence,
and recency on those candidates and adds profile memory and items without a
stored vector back, so nothing is lost. If vector search fails, the API writes
`memory.recall.vector_failed` and falls back to ranking all active items.

## 3. Knowledge index (Foundry IQ search base)

`modules/search.bicep` deploys an Azure AI Search service and gives the API
identity **Search Index Data Reader**. Foundry IQ knowledge bases are built on
the same Search service.

1. Deploy with `deploySearch = true` (default). Use `searchSku = 'basic'` or
   higher when `deployPrivateNetwork = true`; the free tier has no private
   endpoint support.
2. Create an index named `ecosphere-policies` (or set `knowledgeIndex`). The API
   reads these fields when present: `id`, `title` (or `name`, `file_name`,
   `source`, `heading`), `content` (or `chunk`, `text`, `snippet`,
   `description`, `body`), `url` (or `source_url`, `metadata_storage_path`,
   `link`).
3. Load your policy documents (portal import wizard, or the Search REST API).
4. Test retrieval:

```bash
curl -s -X POST "$API/v1/knowledge/query" \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"query":"meal expense limit","top":3}'
```

When configured, `/v1/memory/turn` adds a `knowledge` step and returns
`citations` in the response. The deterministic answer lists the passages with
their source titles in brackets; the model prompt includes the same passages
and asks the model to cite titles. If the search call fails, the step is marked
`warn`, the turn continues with memory only, and `citations` is empty.

## 4. Register the agent in Foundry Agent Service

Declarative instructions live in `agents/knowledge-agent/agent.yaml`. The
OpenAPI tool spec is `agents/knowledge-agent/ecosphere-tools.openapi.yaml`.

1. Open your Foundry project (the `foundryProjectName` output).
2. Create an agent. Paste the `instructions` from `agent.yaml` and choose the
   chat model deployment (`chatModelName`).
3. Add an **OpenAPI tool** with the file
   `agents/knowledge-agent/ecosphere-tools.openapi.yaml`.
   Set the `apiUrl` server variable to the `apiUrl` output. If you deployed
   API Management, use the `apiManagementUrl` output plus the subscription key.
4. Do **not** let the model fill `X-Ecosphere-Tenant` or
   `X-Ecosphere-User`. Set them in the gateway (API Management injects them
   from token claims) or from the session when your app calls the tool.
5. For grounded answers with citations, also attach the `ecosphere-policies`
   index as a Foundry IQ knowledge source, or call `query_knowledge` as a tool.
6. Test with: "Which currency should I use?" after a first turn that says
   "I prefer EUR currency and short answers." and "What is the meal expense
   limit?".
7. Run the eval gate (`POST /v1/evals/run`) as the acceptance check.

The same spec works in Copilot Studio as a custom connector action or in any
OpenAPI-capable agent framework (Microsoft Agent Framework, Semantic Kernel,
LangGraph).

## 5. Copilot Studio / Teams and Microsoft 365 Copilot

These are tenant portal steps; this repository does not automate them:

- **Teams through Copilot Studio:** in Copilot Studio, create an agent, connect
  it to the Foundry agent (or add the OpenAPI tool directly), publish, then
  enable the Teams channel. Attach the knowledge source if you want policy
  answers in Teams.
- **Microsoft 365 Copilot:** package an agent/plugin that calls the same
  OpenAPI spec, with Entra ID auth on the API (API Management JWT validation)
  so the user identity reaches `X-Ecosphere-Tenant` and `X-Ecosphere-User`.
- Keep the API behind API Management or Front Door. Do not publish an agent
  that can call the API without a validated token.

## 6. Human approval loop

`POST /v1/memory/review` records a human decision for a memory item:

```bash
curl -s -X POST "$API/v1/memory/review" \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"id":"mem_...","decision":"approve"}'   # or "reject"
```

- `approve` sets `review_status = approved` and keeps the item active.
- `reject` sets `review_status = rejected` and marks the item `deleted`, so
  recall stops using it. The hard purge job removes it after the retention
  window.
- Every decision writes an audit event `memory.review`.

This is the approval gate for procedural memory: an ops agent can propose a
procedure, a human approves or rejects it, and only approved procedures guide
later runs.

## Honest status

Code paths for embeddings, knowledge retrieval, citations, review, and purge
are covered by unit and API tests with fake transports. The Foundry Agent
Service registration, the Search index creation, and the Teams/Copilot portal
steps were **not** run against a live Azure subscription from this repository.
