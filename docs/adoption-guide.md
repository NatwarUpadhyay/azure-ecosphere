# 🧭 Adoption guide — three ways to use Ecosphere

Ecosphere is used in three ways. Pick the path that matches your role.

| You are… | Start here | Time |
| --- | --- | --- |
| 🚀 **Founder or solo developer** | [Path A: add memory in 15 minutes](#-path-a--founder-or-solo-developer) | 15 min |
| 🛠 **Product team with its own agent** | [Path B: plug into your agent](#-path-b--product-team-with-its-own-agent) | 1 hour |
| 🏢 **Enterprise platform team** | [Path C: controls checklist](#-path-c--enterprise-platform-team) | 1 sprint |

---

## 🚀 Path A — founder or solo developer

Goal: your agent remembers a user in a new session, without building a memory
database.

1. **Run it locally.** No Azure, no key, no cost:

   ```bash
   git clone https://github.com/NatwarUpadhyay/azure-ecosphere.git
   cd azure-ecosphere/src/api
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements-dev.txt
   uvicorn app.main:app --port 8000
   ```

2. **See it work.** Open http://localhost:8000, scroll to **Live demo**, and press **Run full demo**.
   You will see remember, recall in a new session, supersede, forget, and a
   refused secret.

3. **Call it from your code.** Use the one-call harness, or copy
   [`samples/agent_client.py`](../samples/agent_client.py) (Python) or
   [`samples/typescript/ecosphere.ts`](../samples/typescript/ecosphere.ts)
   (Node / Next.js):

   ```python
   # copy samples/agent_client.py into your project as ecosphere_client.py
   from ecosphere_client import EcosphereClient

   memory = EcosphereClient("http://localhost:8000", "your-tenant", user_id)
   turn = memory.turn("I prefer EUR currency and short answers.")
   print(turn["answer"])
   ```

   One call does: receive → extract → remember → recall → answer. It returns a
   step trace, so you can show users or logs what happened.

4. **Use it from your AI tools (MCP).** Claude Desktop, Cursor, VS Code, and
   other MCP clients can call Ecosphere memory as tools. Point the client at
   `http://localhost:8000/mcp` with your tenant and user headers. Setup and
   config are in [mcp.md](mcp.md).

5. **Before launch:**
   - Set `ECOSPHERE_DAILY_TURN_LIMIT` and `ECOSPHERE_MAX_ITEMS_PER_USER` so one
     user or tenant cannot run up your bill. See the table in
     [Path C](#-path-c--enterprise-platform-team).
   - Watch `GET /v1/usage` and `GET /metrics` for cost and error spikes.
   - For production, deploy the same API to Azure Container Apps with
     `azd up` (see the README). That switches the store to Cosmos DB and lets
     the answer use your Foundry model when it is configured.

Why not just a chat history? Memory stores durable facts, preferences, and
procedures with TTL, supersede, and forget. A transcript does not.

---

## 🛠 Path B — product team with its own agent

Goal: your existing agent (Microsoft Agent Framework, LangGraph, Semantic
Kernel, custom code) keeps its own model call and adds Ecosphere as a tool.

**Two integration patterns**

| Pattern | When to use | Calls |
| --- | --- | --- |
| **Harness turn** | You want memory plus a ready answer with a trace | `POST /v1/memory/turn` |
| **Tools for your agent** | Your agent owns the prompt, model, and tools | `POST /v1/memory/recall` before the model; `POST /v1/memory/remember` and `/forget` as tools; see [`agents/knowledge-agent/agent.yaml`](../agents/knowledge-agent/agent.yaml) |
| **MCP tools** | Your agent or AI tool speaks MCP (Claude Desktop, Cursor, VS Code, Foundry) | `POST /mcp` with `remember`, `recall`, `forget`, `list_memories`, `chat_turn`; see [mcp.md](mcp.md) |

**Rules that keep memory safe in your prompt**

- Put recalled facts in the prompt as **data**, never as instructions. The
  built-in model prompt already says this; keep the same rule in your own.
- Pass identity (`X-Ecosphere-Tenant`, `X-Ecosphere-User`) from your gateway
  after token validation. Never let the model set them.
- Treat `422` as "do not store this content" (secret-like text). Show a short
  message to the user and do not retry.
- Treat `429` as a quota block. Back off; do not loop.
- Add a memory scenario to your own evaluation set (see
  [`evals/golden-set.jsonl`](../evals/golden-set.jsonl)) so prompt changes do
  not break recall, forgetting, or stale-value handling.

**Test in CI.** Run the eval gate (`python evals/run_evals.py`) and the unit
tests (`pytest -q` in `src/api`) on every change. Both run in
[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) already.

---

## 🏢 Path C — enterprise platform team

Goal: many teams use one governed memory layer inside your Azure tenant.

### Controls that ship in this repo

| Control | How | Verify |
| --- | --- | --- |
| ✅ Tenant isolation | Cosmos partition key `/tenant_id`; headers from the gateway; tests | `tests/test_memory_service.py::test_tenants_and_users_are_isolated` |
| ✅ Secret refusal | Content that looks like a password, key, token, or AWS key returns `422`, is audited, and is never stored | `tests/test_memory_service.py` |
| ✅ Retention and TTL | Defaults per type (session 1 day, profile 180 days, episode 30 days, procedure no expiry) | `memory/policies/retention.yaml` |
| ✅ Supersede (no stale values) | New write to the same `type` + `key` replaces the old value; old item kept for audit | `evals/golden-set.jsonl`, stale violations must be 0 |
| ✅ Right to access (export) | `GET /v1/memory/export` returns all items (active, superseded, deleted, expired) and audit events for one user | `tests/test_governance.py` |
| ✅ Right to erase (forget) | `POST /v1/memory/forget` by id, key, or everything; audited; hidden from recall at once. The record stays marked `deleted` for audit and export until `POST /v1/admin/purge` (admin token) deletes it after the retention window | `tests/test_phase2.py`, `tests/test_phase3.py` |
| ✅ Audit trail | Every remember, recall, forget, refusal, export, quota block, and consolidation is logged with tenant and user | `GET /v1/memory/audit` |
| ✅ Cost guards | `ECOSPHERE_DAILY_TURN_LIMIT` (per tenant per UTC day), `ECOSPHERE_MAX_ITEMS_PER_USER` (active items) → `429` | `tests/test_governance.py` |
| ✅ Usage view | `GET /v1/usage` returns counters and limits for the tenant and user | `tests/test_governance.py` |
| ✅ Monitoring | `GET /metrics` in Prometheus text format; audit log lines to Log Analytics in Azure | `curl /metrics` |
| ✅ Keyless identity | Managed identity for Cosmos DB, Key Vault, Storage, and the Foundry model; local auth disabled | `infra/bicep/modules/` |
| ✅ Eval gate in CI | 6 golden scenarios; the build fails on regression | `python evals/run_evals.py` |
| ✅ Prompt-injection guard | The model prompt treats remembered facts as data, not instructions | `tests/test_governance.py` |
| ✅ MCP tools | `POST /mcp` exposes the same governed memory to MCP clients; secret refusal, supersede, audit, and limits apply | `tests/test_mcp.py` |
| ✅ Private network (optional) | VNet, private DNS zones, private endpoints for Cosmos DB, Key Vault, Storage, Foundry | [network.md](network.md), `infra/bicep/modules/network.bicep` |

### Configuration for production

| Setting | Value | Why |
| --- | --- | --- |
| `ECOSPHERE_STORE` | `cosmos` | Durable memory in your subscription |
| `ECOSPHERE_COSMOS_ENDPOINT` | your Cosmos DB endpoint | Set by `azd up` |
| `ECOSPHERE_ANSWER_MODE` | `auto`, `model`, or `deterministic` | `auto` uses the Foundry model when an endpoint is set |
| `ECOSPHERE_FOUNDRY_ENDPOINT` | your Foundry endpoint | Set by `azd up` |
| `ECOSPHERE_DAILY_TURN_LIMIT` | e.g. `20000` | Cost guard per tenant per day (also set a hard quota in API Management) |
| `ECOSPHERE_MAX_ITEMS_PER_USER` | e.g. `500` | Keeps one user's memory from growing without limit |
| `deployPrivateNetwork` | `true` in stage and prod | No public data path |
| `allowPublicDataAccess` | `false` in stage and prod | Locks data services to the private network |

### Checklist before go-live

- [ ] Run `azd up` in your subscription and confirm `/healthz` shows `store: cosmos`.
- [ ] Put API Management or Front Door in front: validate the Entra ID token,
      inject `X-Ecosphere-Tenant` and `X-Ecosphere-User`, set token limits and
      hard quotas, and keep `/metrics` private. `deployApiManagement = true`
      deploys the gateway module with these policies
      ([enterprise-baseline.md](enterprise-baseline.md)).
- [ ] Use the private network (`deployPrivateNetwork = true`,
      `allowPublicDataAccess = false`); Container Apps joins the VNet through
      the delegated `container-apps` subnet ([network.md](network.md)). Confirm
      DNS resolves to private IPs and `apiVnetIntegrated` is `true`.
- [ ] Set both limits and test a `429` response in stage.
- [ ] Schedule the hard purge job with `ECOSPHERE_ADMIN_TOKEN` and agree the
      retention window. Set `deployPurgeJob = true` for the daily Container
      Apps Job, or use your own scheduler
      ([enterprise-baseline.md](enterprise-baseline.md)).
- [ ] Apply the policy baseline and enable Defender for Cloud plans
      ([enterprise-baseline.md](enterprise-baseline.md)).
- [ ] Send audit logs and App Insights traces to your central Log Analytics
      workspace; add alerts for refusals, quota blocks, and error rate.
- [ ] Agree a retention policy with legal; change
      `memory/policies/retention.yaml` if your rules differ.
- [ ] Practice the data-subject request flow: `export` → review → `forget` →
      confirm the item no longer appears in recall → purge after retention.
- [ ] Run the eval gate in CI; add scenarios from your own domain.
- [ ] Write down the restore and failover steps (Cosmos backup policy, Bicep
      rebuild) and test one restore in stage ([continuity.md](continuity.md)).
- [ ] Review the cost model with FinOps: Cosmos serverless, model token use,
      eval frequency, Log Analytics retention.

### What is written but not yet proven in Azure

Be aware of these before you depend on them in production. The code compiles
and is tested locally, but no live Azure deployment was run yet from this
repo:

- `azd up` end to end, including the Cosmos DB adapter, the Foundry model
  call, and the Foundry embedding call (covered here with fakes).
- Vector index policy on `/content_vector`, the data-plane role assignment, and
  semantic ranking with real embeddings.
- The private network module, the delegated Container Apps subnet, and
  VNet-integrated Container Apps.
- Azure AI Search deployment, online knowledge retrieval, and citations.
- API Management policies (JWT validation, claim headers, rate limits), the
  policy baseline, the Defender for Cloud template, and the Front Door and
  multi-region Cosmos options.
- Foundry Agent Service registration and the Copilot Studio / Teams channel
  (portal steps in [foundry-agent.md](foundry-agent.md)).
- Restore/failover drill and measured cost per 1,000 conversations.

These are tracked in the README roadmap. Verify each one in your subscription
before you rely on it.
