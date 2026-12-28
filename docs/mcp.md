# 🔌 MCP endpoint — memory for your AI tools

Ecosphere speaks the **Model Context Protocol (MCP)**. Claude Desktop, Cursor,
VS Code, and other MCP clients can call Ecosphere memory as tools. This is the
feature idea we took from **OpenMemory MCP** on Product Hunt (shared memory for
AI tools, with a way to see and manage what is stored).

The endpoint is stateless. It uses JSON-RPC 2.0 over plain HTTP
(`POST /mcp`), the Streamable HTTP transport with JSON responses. No extra
package is needed on the server.

> ⚠️ **Honest status:** the endpoint is tested locally with HTTP calls
> (`src/api/tests/test_mcp.py`). It also passed a live check with the official
> MCP Python SDK client: initialize, tool list, remember, recall, chat_turn,
> secret refusal, list, and forget. We did not run it inside Claude Desktop or
> Cursor here. MCP client config shapes differ, so check your client's docs.

## 1. Start the API

```bash
cd src/api
pip install -r requirements-dev.txt
uvicorn app.main:app --port 8000
```

## 2. Point your MCP client at it

Most MCP clients take a JSON config like this (Claude Desktop: **Settings →
Connectors → Add custom connector**, or `claude_desktop_config.json`; Cursor:
`.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "ecosphere": {
      "type": "http",
      "url": "http://localhost:8000/mcp",
      "headers": {
        "X-Ecosphere-Tenant": "contoso",
        "X-Ecosphere-User": "u_482"
      }
    }
  }
}
```

Use one `X-Ecosphere-User` per person. In Azure, put API Management or your
gateway in front of `/mcp` and let the gateway inject both headers from a
validated token, as it does for the REST API.

## 3. What the tools do

| Tool | What it does | Audit and safety |
| --- | --- | --- |
| `remember` | Store one memory. Same `type` + `key` supersedes the old value. | Secret-like content is refused with `isError: true` and audited. |
| `recall` | Ranked memories for a query (keyword, semantic, entity, confidence, recency, usage). | Audited. |
| `forget` | Delete by `ids`, by `key`, or `everything: true`. | Audited. Hidden from recall at once. |
| `list_memories` | List active items for the user. `include_inactive` shows all statuses. | Read-only. |
| `chat_turn` | One message through the harness: extract → remember → recall → knowledge (when configured) → answer, with a step trace and citations. | Same rules as `POST /v1/memory/turn`. |
| `query_knowledge` | Knowledge passages with source titles from Azure AI Search. | Returns `isError: true` when knowledge is off. Counted in `knowledge_queries`. |
| `review_memory` | Approve or reject a memory item (for example a proposed procedure). | Audited as `memory.review`. A rejected item leaves recall. |
| `plan_deployment` | Turn a plain-English cloud requirement into a deployment plan (compute, storage, region, policies, Bicep parameters, cost drivers, questions). | Audited as `cloud.plan.created`; never deploys; a second user must approve the plan. See [cloud-planner.md](cloud-planner.md). |

Supported JSON-RPC methods: `initialize`, `notifications/initialized`, `ping`,
`tools/list`, `tools/call`. Protocol versions: `2025-06-18`, `2025-03-26`,
`2024-11-05`. Unknown methods return `-32601`; unknown tools return `-32602`.

## 4. Try it with curl

```bash
# 1. handshake
curl -s -X POST http://localhost:8000/mcp \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"curl","version":"1"}}}'

# 2. list tools
curl -s -X POST http://localhost:8000/mcp \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'

# 3. remember
curl -s -X POST http://localhost:8000/mcp \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"remember","arguments":{"type":"profile","key":"currency","content":"User prefers EUR currency."}}}'

# 4. recall
curl -s -X POST http://localhost:8000/mcp \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"recall","arguments":{"query":"which currency?"}}}'
```

## 5. Where this came from — Product Hunt field notes

We looked at memory products launched on Product Hunt. The table shows the
best feature of each and what Ecosphere took or already has.

| Product (Product Hunt) | Best feature | In Ecosphere |
| --- | --- | --- |
| [OpenMemory MCP](https://www.producthunt.com/products/openmemory-mcp-2) | Memory as an MCP tool for AI tools, plus a dashboard to see it | ✅ **Added: `POST /mcp`**; the console shows stored memory and audit |
| [Mem0](https://www.producthunt.com/products/mem0-5) | Simple `add` / `search` memory calls per user | ✅ `remember` / `recall` (REST and MCP) |
| [Graphiti](https://www.producthunt.com/products/graphiti) | Temporal facts: update the current value, keep history | ✅ Supersede on `type` + `key`; old items kept for audit |
| [Byterover](https://www.producthunt.com/products/byterover) | Human-manageable memory: view, delete, organize | ✅ Memory tab, `list_memories`, `forget` |
| [Memori](https://www.producthunt.com/products/memori-labs/launches/memori-5) | Memory from agent activity, not only chat | ⏭ Not added; `episode` and `procedure` types can hold it, but trace capture is not built |
| [Cognee](https://www.producthunt.com/products/cognee) | Knowledge graph pipeline | ⏭ Not added; recall uses keyword, entity, confidence, recency, usage |

Costs and limits still apply to MCP tool calls. `GET /v1/usage` counts them in
`mcp_calls`, and successful `query_knowledge` calls also in `knowledge_queries`.
The tool list has 8 tools; the tests check the names, schemas, and error paths
(`src/api/tests/test_mcp.py`).
