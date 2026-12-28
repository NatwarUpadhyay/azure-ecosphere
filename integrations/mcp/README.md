# MCP configs for Ecosphere

Ecosphere exposes eight memory and planning tools over one MCP endpoint:
`http://localhost:8000/mcp` (JSON-RPC over HTTP). Identity travels in two
headers: `X-Ecosphere-Tenant` and `X-Ecosphere-User`. Use one user id per
person, and never put real secrets in memory.

## 1. Start the server

```bash
make demo        # from the repo root: API + console at http://localhost:8000, no Azure needed
# or: docker compose up --build
# or: cd src/api && pip install -r requirements.txt && uvicorn app.main:app --port 8000
```

## 2. Copy the config for your client

| Client | File | Where it goes |
| --- | --- | --- |
| Claude Desktop | [claude-desktop.json](claude-desktop.json) | Settings -> Connectors -> Add custom connector, or merge into `claude_desktop_config.json` |
| Cursor | [cursor.mcp.json](cursor.mcp.json) | `.cursor/mcp.json` in your project, or the global Cursor MCP settings |
| VS Code (Copilot) | [vscode.mcp.json](vscode.mcp.json) | `.vscode/mcp.json` in your project |
| Any other MCP client | use the URL and the two headers from any file above | client's MCP config |

MCP client config shapes change between versions and products. These files
follow the documented shapes for HTTP servers at the time of writing. We did
not run Claude Desktop, Cursor, or VS Code in this repository's checks: the
protocol itself is tested over HTTP (`src/api/tests/test_mcp.py`, `docs/mcp.md`).
If a client rejects the `type` field, remove it and keep `url` and `headers`,
or check that client's docs.

## 3. Ask your agent

In Claude Desktop, Cursor, or VS Code chat:

> Use the ecosphere tools: remember that I prefer EUR currency and short
> answers, then recall it when I ask which currency to use.

Tools: `remember`, `recall`, `forget`, `list_memories`, `chat_turn`,
`query_knowledge`, `review_memory`, `plan_deployment`. Details: `docs/mcp.md`.

## Azure

In Azure, put API Management or your gateway in front of `/mcp` and let the
gateway inject both headers from a validated token (see `SECURITY.md`). Do not
ship a static `X-Ecosphere-User` header to production.
