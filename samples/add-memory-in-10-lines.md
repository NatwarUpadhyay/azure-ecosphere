# Add memory to your agent in 10 lines

The memory API is plain HTTP. Any agent framework can call it.

## 1. Start the API locally

```bash
cd src/api
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000 for the console.

## 2. Remember, recall, forget (curl)

```bash
API=http://localhost:8000
H1="X-Ecosphere-Tenant: contoso"
H2="X-Ecosphere-User: u_482"

# remember a preference (a new write to the same key supersedes the old one)
curl -s -X POST $API/v1/memory/remember -H "$H1" -H "$H2" -H "Content-Type: application/json" \
  -d '{"type":"profile","key":"currency","content":"User prefers EUR currency and short answers."}'

# in a brand new session: recall with only the user id and the query
curl -s -X POST $API/v1/memory/recall -H "$H1" -H "$H2" -H "Content-Type: application/json" \
  -d '{"query":"Which currency should I use?","limit":3}'

# forget one key slot
curl -s -X POST $API/v1/memory/forget -H "$H1" -H "$H2" -H "Content-Type: application/json" \
  -d '{"key":"currency"}'
```

## 3. Use a ready-made client

- **Python:** copy [`agent_client.py`](agent_client.py) into your project. It
  wraps turn, remember, recall, forget, export, and usage. Run
  `python samples/agent_client.py` for a live 10-step demo against a local API.
- **TypeScript / Node / Next.js:** copy [`typescript/ecosphere.ts`](typescript/ecosphere.ts).
  It uses `fetch` only, so it has no dependencies.

```python
from ecosphere_client import EcosphereClient

memory = EcosphereClient("http://localhost:8000", "contoso", "u_482")
turn = memory.turn("I prefer EUR currency and short answers.")
print(turn["answer"])            # one call: extract, remember, recall, answer
turn = memory.turn("Which currency should I use?", session_id="sess_new")
print(turn["answer"])            # recalls from memory, no chat history
```

Minimal version without the helper:

```python
import httpx

def recall(tenant, user, query):
    headers = {"X-Ecosphere-Tenant": tenant, "X-Ecosphere-User": user}
    return httpx.post("http://localhost:8000/v1/memory/recall", headers=headers,
                      json={"query": query}, timeout=10).json()["hits"]
```

## 4. Use it from Claude Desktop, Cursor, or VS Code (MCP)

Ecosphere also speaks the Model Context Protocol at `POST /mcp`. Add this to
your MCP client config and the client gets `remember`, `recall`, `forget`,
`list_memories`, and `chat_turn`:

```json
{
  "mcpServers": {
    "ecosphere": {
      "type": "http",
      "url": "http://localhost:8000/mcp",
      "headers": {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}
    }
  }
}
```

See [docs/mcp.md](../docs/mcp.md) for curl examples and client notes.

## 5. Azure mode

Set `ECOSPHERE_STORE=cosmos` and `ECOSPHERE_COSMOS_ENDPOINT` to the endpoint from
`azd up`. The API uses managed identity. No keys in code.

## Rules the API enforces for you

- Secrets in content are refused and audited.
- Same type and key supersedes the old value (no stale memory).
- TTL defaults apply per type (see `memory/policies/retention.yaml`).
- Tenant and user come from headers set by the gateway, not from the model.
