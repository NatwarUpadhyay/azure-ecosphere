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

## 3. Python helper (10 lines)

```python
import httpx

API = "http://localhost:8000"

def memory_call(path, tenant, user, body):
    headers = {"X-Ecosphere-Tenant": tenant, "X-Ecosphere-User": user}
    return httpx.post(f"{API}{path}", headers=headers, json=body, timeout=10).json()

def recall(tenant, user, query):
    return memory_call("/v1/memory/recall", tenant, user, {"query": query})["hits"]
```

## 4. Azure mode

Set `ECOSPHERE_STORE=cosmos` and `ECOSPHERE_COSMOS_ENDPOINT` to the endpoint from
`azd up`. The API uses managed identity. No keys in code.

## Rules the API enforces for you

- Secrets in content are refused and audited.
- Same type and key supersedes the old value (no stale memory).
- TTL defaults apply per type (see `memory/policies/retention.yaml`).
- Tenant and user come from headers set by the gateway, not from the model.
