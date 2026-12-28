---
name: ecosphere-memory
description: Give an AI agent governed long-term memory with Ecosphere (REST or MCP). Use when a user wants their agent to remember users across sessions, recall facts, forget data, or add memory to an existing app. Runs locally with no Azure account.
---

# Ecosphere memory for an agent

Ecosphere is a governed memory layer: typed memory (profile, procedure,
episode, session), supersede on a key slot, TTL, forget, export, an audit
chain, and eight MCP tools. Local mode needs no Azure account and no model.

## When to use

- The user asks for "memory for my agent", "remember users across sessions",
  "context engineering", or "MCP memory server".
- You need per-user memory with tenant isolation, expiry, and an audit trail.
- You want a local demo before touching Azure.

## Step 1 — start the server

```bash
cd src/api && pip install -r requirements.txt && uvicorn app.main:app --port 8000
# or, from the repo root: make demo   (in-memory store, console at http://localhost:8000)
```

Identity always travels in two headers: `X-Ecosphere-Tenant` and
`X-Ecosphere-User`. One user id per person. Never put real secrets in memory:
secret-like content is refused with `422` and audited.

## Step 2 — choose MCP or REST

**MCP** (Claude Desktop, Cursor, VS Code, any MCP client). Copy the config from
`integrations/mcp/`:

```json
{
  "mcpServers": {
    "ecosphere": {
      "type": "http",
      "url": "http://localhost:8000/mcp",
      "headers": { "X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482" }
    }
  }
}
```

Tools: `remember`, `recall`, `forget`, `list_memories`, `chat_turn`,
`query_knowledge`, `review_memory`, `plan_deployment`.

**REST**:

```bash
curl -s -X POST http://localhost:8000/v1/memory/remember \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" -H "Content-Type: application/json" \
  -d '{"type":"profile","key":"currency","content":"I prefer EUR currency and short answers."}'

curl -s -X POST http://localhost:8000/v1/memory/recall \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" -H "Content-Type: application/json" \
  -d '{"query":"which currency should I use?","limit":5}'
```

## Step 3 — wire it into the loop

1. Before the model call: `recall` with the user's message and put the top
   items into the context (or preview the assembled window with
   `POST /v1/memory/context`).
2. After the answer: `remember` durable facts (profile, procedure) with a
   `key` so a corrected value supersedes the old one.
3. On a data request: `forget` by ids, key, or everything. Use
   `GET /v1/memory/export` for an access request.
4. For deployments: never execute from a plan. Use `plan_deployment`, then a
   second user approves the plan hash (`POST /v1/cloud/plan/approve`).

## Verify before you say it works

```bash
make test        # 283 tests, 95% coverage gate
make evals       # memory 6/6, planner 12/12
curl -s http://localhost:8000/healthz
```

Check the answer: recall returns the item you stored, and
`GET /v1/memory/audit/verify` returns `valid: true`.

## Guardrails

- Live Azure (`azd up`, Foundry, Search, Cosmos) is **not verified** in the
  repo. Say so if the user asks for production readiness.
- Do not write tokens or keys into files, configs, or commits.
- Do not claim prices or savings without the user's own inputs
  (`scripts/roi_calculator.py`).
- More detail: `docs/mcp.md`, `docs/context-engineering.md`, `docs/memory-design.md`.
