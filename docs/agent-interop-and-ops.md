# Agent interoperability and operations (v2.0.0)

This page covers the five architecture demands shipped in v2.0.0 from the
60-agent swarm's proposed list: **A24** OpenTelemetry GenAI trace export,
**A25** A2A agent-to-agent endpoint, **A26** Entra Agent ID and per-agent
identity tokens, **27** idempotency keys and signed webhooks, and **A30** SSE
streaming run trace.

All five run in local mode and are covered by tests. Each one has a limit that
matters before production use. Read the **Not verified** column before you
claim cloud or protocol compliance.

| Demand | Local feature | Proof | Not verified |
| --- | --- | --- | --- |
| A24 | OTLP/HTTP JSON traces with GenAI-style span names and attributes; local trace store; optional POST to `<endpoint>/v1/traces` | `src/api/app/otel.py`, `tests/test_platform.py` | A real OpenTelemetry collector, Azure Monitor, or vendor backend; live export |
| A25 | Public agent card at `/.well-known/agent-card.json`; JSON-RPC `POST /a2a` with `message/send`, `message/stream`, and `tasks/get` | `src/api/app/a2a.py`, `tests/test_platform.py` | An external A2A client, push notifications, and the official A2A conformance suite |
| A26 | Per-tenant blueprint id, one stable id per team agent, locally signed HS256 agent tokens, token verify route | `src/api/app/agent_identity.py`, `tests/test_platform.py` | Microsoft Entra Agent ID provisioning, Entra-issued tokens, Microsoft Graph policy checks |
| A27 | `Idempotency-Key` replay guard on mutating `/v1` routes; signed webhooks with HMAC-SHA256 and one event fan-out | `src/api/app/idempotency.py`, `src/api/app/webhooks.py`, `tests/test_platform.py` | A multi-replica key store, webhook retry queue, real external receiver verification |
| A30 | `POST /v1/agents/run/stream` sends `run.started`, `agent.step`, `run.completed`, or `run.error` as SSE | `src/api/app/orchestrator.py`, `src/api/app/main.py`, `tests/test_platform.py` | Long-lived production streams behind proxies, client reconnect, multi-replica event bus |

The console has a ninth tab, **Agent ops**. It shows live states for all five
features: stream trace, idempotent replay check, webhook registration and test
delivery, agent identity tokens, A2A card and message, and OTLP export.

## 1. OpenTelemetry GenAI trace export (A24)

Every team run through `POST /v1/agents/run`, `POST /v1/agents/run/stream`, or
`POST /a2a` (`message/send` or `message/stream`) is recorded in a bounded
in-process trace store for that tenant and user.

- Root span: `invoke_agent ecosphere.team <route>`.
- Child span per agent step: `invoke_agent <agent>`.
- Span ids are 16 hex characters; trace ids are 32 hex characters.
- Attributes use GenAI-style names: `gen_ai.operation.name`,
  `gen_ai.system`, `gen_ai.agent.name`, `gen_ai.agent.id`,
  `gen_ai.request.model`, `gen_ai.response.finish_reasons`, plus
  `ecosphere.run_id`, `ecosphere.route`, `ecosphere.step.status`, and handoff
  target.
- The payload follows the OTLP/HTTP JSON trace shape: `resourceSpans` ->
  `scopeSpans` -> `spans`. `service.name` defaults to `ecosphere`.

| Method | Path | Result |
| --- | --- | --- |
| `GET` | `/v1/observability/genai?limit=10` | `mode`, `endpoint_configured`, trace summaries, span count, and the OTLP JSON payload |
| `POST` | `/v1/observability/export` | Sends the payload to `ECOSPHERE_OTEL_ENDPOINT/v1/traces`, or returns `exported: false` with the local OTLP JSON and a clear reason |

Configuration:

- `ECOSPHERE_OTEL_ENDPOINT`: optional OTLP/HTTP base URL, for example
  `http://localhost:4318`.
- `ECOSPHERE_OTEL_SERVICE_NAME`: resource `service.name`, default `ecosphere`.

```bash
curl -s http://127.0.0.1:8000/v1/observability/genai \
  -H 'X-Ecosphere-Tenant: contoso' -H 'X-Ecosphere-User: u_482' | python -m json.tool | head -40

curl -s -X POST http://127.0.0.1:8000/v1/observability/export \
  -H 'X-Ecosphere-Tenant: contoso' -H 'X-Ecosphere-User: u_482'
```

When no endpoint is set, export returns `exported: false` and
`reason: ECOSPHERE_OTEL_ENDPOINT is not set. Local OTLP JSON only.` The span
payload is real; a live collector export is not verified by the repo tests.
No token counts are invented: `gen_ai.usage.*` is absent because no model
token usage is measured in local mode.

```mermaid
flowchart LR
    run["Team run result<br/>run_id, route, steps, duration"] --> store["Trace store<br/>bounded, per tenant and user"]
    store --> view["GET /v1/observability/genai<br/>OTLP JSON payload"]
    store --> exp{"POST /v1/observability/export<br/>endpoint set?"}
    exp -->|"no"| local["exported false<br/>local OTLP JSON returned"]
    exp -->|"yes"| send["POST endpoint/v1/traces"]
    send -->|"ok"| ok["exported true<br/>otel_exports + 1"]
    send -->|"error"| fail["exported false<br/>otel_export_failures + 1"]
```

## 2. A2A agent-to-agent endpoint (A25)

This is a working A2A-shaped surface over the same bounded team. It uses
message, part, task, status-update, and artifact-update shapes from the public
A2A protocol style. It is **not** certified against the A2A conformance suite,
and no external A2A client is run.

### Agent card

`GET /.well-known/agent-card.json` returns the public card. Set
`ECOSPHERE_PUBLIC_URL` to the URL an external agent should call; the default
is `http://127.0.0.1:8000`.

The card advertises streaming as `true`, push notifications as `false`, three
skills (`memory`, `cloud-plan`, `architecture-review`), and the two identity
headers as `apiKey` security schemes.

### JSON-RPC methods

`POST /a2a` takes JSON-RPC 2.0 with the same `X-Ecosphere-Tenant` and
`X-Ecosphere-User` headers.

| Method | Params | Result |
| --- | --- | --- |
| `message/send` | `{"message": {"role": "user", "parts": [{"kind": "text", "text": "..."}]}}` | Completed `task` with one text artifact and metadata (`route`, `run_id`, `audit_chain_valid`) |
| `message/stream` | Same message params | SSE `data:` lines carrying JSON-RPC results: `status-update` working, per-step status, `artifact-update`, and final `status-update` completed |
| `tasks/get` | `{"id": "<task or run id>"}` | The saved checkpoint task: `working` if not complete, or the completed task |

Errors use JSON-RPC codes: `-32700` parse error, `-32600` invalid request,
`-32601` method not found, `-32602` invalid params, and `-32001` task not
found.

```bash
curl -s -X POST http://127.0.0.1:8000/a2a \
  -H 'Content-Type: application/json' \
  -H 'X-Ecosphere-Tenant: contoso' -H 'X-Ecosphere-User: u_482' \
  -d '{"jsonrpc":"2.0","id":1,"method":"message/send","params":{"message":{"role":"user","parts":[{"kind":"text","text":"I prefer EUR currency."}]}}}'
```

Limits: no push notification config route, no task cancel, no agent-to-agent
delegation loop. The endpoint is covered by local tests only.

```mermaid
sequenceDiagram
    participant E as External agent
    participant API as POST /a2a
    participant T as Bounded team
    participant CK as Checkpoint store
    E->>API: GET /.well-known/agent-card.json
    API-->>E: card with url, skills, security schemes
    E->>API: JSON-RPC message/send
    API->>T: run_team in local mode
    T->>CK: save checkpoint after each hop
    T-->>API: answer, handoffs, audit chain state
    API-->>E: task completed with text artifact
    E->>API: JSON-RPC tasks/get with task id
    API->>CK: load checkpoint for tenant and user
    CK-->>API: saved result
    API-->>E: completed task
```

## 3. Entra Agent ID and per-agent identity tokens (A26)

Each tenant gets one deterministic blueprint id (UUIDv5) and each of the six
team agents gets one stable agent id. The manifest shows the scopes and tool
allow-lists the agent already has.

| Method | Path | Result |
| --- | --- | --- |
| `GET` | `/v1/agents/identities` | Blueprint id, mode, one identity row per team agent, Entra labels, and the caveat |
| `POST` | `/v1/agents/identity/token` | Body `{"agent": "policy", "ttl_seconds": 900}`. Returns a short-lived local HS256 token and its claims |
| `POST` | `/v1/agents/identity/verify` | Body `{"token": "..."}`. Checks signature, issuer, audience, expiry, tenant, user, agent subject, and blueprint |

Claims include `iss: ecosphere-local`, `aud: ecosphere-api`, `sub` (agent id),
`jti`, `tenant_id`, `user_id`, `agent`, `blueprint_id`, `scope`, `iat`, and
`exp`.

Configuration:

- `ECOSPHERE_AGENT_TOKEN_SECRET`: optional HMAC secret. Empty means a random
  secret per API process.
- `ECOSPHERE_AGENT_TOKEN_TTL_SECONDS`: default token lifetime, 1 to 3600.
- `ECOSPHERE_ENTRA_TENANT_ID` and `ECOSPHERE_ENTRA_BLUEPRINT_APP_ID`: optional
  labels shown in the manifest. The mode becomes
  `entra-blueprint-configured`, and `live_verified` stays `false`.

**Not verified:** no Microsoft Graph request is made, no Entra Agent ID is
provisioned, and no Entra-issued token is accepted or validated. The local
token is not a substitute for an Entra workload identity token in Azure. A
production Azure deployment still needs API Management token validation and
the Entra Agent ID setup that matches your tenant.

## 4. Idempotency keys and signed webhooks (A27)

### Idempotency keys

Send `Idempotency-Key: <key>` on a mutating `/v1` call (`POST`, `PUT`,
`PATCH`, `DELETE`). Keys are 1 to 80 characters from letters, digits, `.`,
`_`, `:`, and `-`.

- The first `2xx` response is stored in process memory for 24 hours, scoped by
  tenant, user, method, path, and key, with a SHA-256 fingerprint of the body.
- A repeat with the same body returns the stored status, headers, and body,
  adds `Idempotent-Replayed: true`, and increments `idempotent_replays`. The
  route does not run again, so no duplicate run, audit row, or webhook fires.
- The same key with a different body returns `409`.
- A second call with the same key while the first is still running returns
  `409`.
- A bad key returns `400`. Non-2xx responses are not stored, so the client can
  fix the request and retry with the same key.
- Streaming routes (`/stream`) and `/v1/admin/*` are skipped. `/a2a` is not a
  `/v1` route and is not covered by this guard.

Limit: the key table is one process with at most 500 entries. For more than one
replica, put the key table in a shared store or enforce it at API Management.

### Signed webhooks

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/v1/webhooks` | Body `{"url": "https://...", "events": ["agents.run"]}`. Returns the secret once |
| `GET` | `/v1/webhooks` | List this user's registrations, never the secret, plus known event names |
| `DELETE` | `/v1/webhooks/{id}` | Remove a registration |
| `POST` | `/v1/webhooks/{id}/test` | Send one signed `webhook.test` event |

Supported events: `agents.run`, `cloud.plan.created`, `cloud.plan.approved`,
`arch.swarm.run`, and `webhook.test`.

- URLs must be `https`, except `http` is allowed for `localhost`, `127.0.0.1`,
  and `::1` for local tests. Credentials in URLs are refused. Up to three
  webhooks per user.
- Each request carries `X-Ecosphere-Event`, `X-Ecosphere-Delivery`,
  `X-Ecosphere-Timestamp`, and `X-Ecosphere-Signature: t=<unix>,v1=<hex>`.
- The signature is `HMAC-SHA256(secret, "<timestamp>.<raw body>")`.
- A receiver should reject timestamps older than 5 minutes and use a
  constant-time compare. Python example:

```python
import hashlib, hmac, time

def verify(secret: str, header: str, body: bytes, tolerance: int = 300) -> bool:
    parts = dict(piece.split("=", 1) for piece in header.split(",") if "=" in piece)
    timestamp = parts.get("t", "")
    if not timestamp.isdigit() or abs(time.time() - int(timestamp)) > tolerance:
        return False
    expected = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, parts.get("v1", ""))
```

```mermaid
sequenceDiagram
    participant C as Client with Idempotency-Key
    participant M as Idempotency middleware
    participant API as Route handler
    participant S as Key table
    participant H as Webhook receiver
    C->>M: POST /v1/agents/run key=k
    M->>S: lookup tenant, user, path, k, body hash
    alt first call
        M->>API: run handler once
        API-->>M: 200 result, audit, trace
        M->>S: store response for 24 hours
        API->>H: signed event, one attempt
        M-->>C: 200 result
    else same body
        M-->>C: stored 200 + Idempotent-Replayed true
    else different body or in flight
        M-->>C: 409 conflict
    end
```

Limit: delivery is one best-effort HTTP attempt with a 3-second timeout. A
failed delivery is recorded on the webhook's `last_delivery` and counted, but
there is no retry queue or dead-letter store. A slow or failing receiver does
not fail the API action. External receiver delivery is not verified by repo
tests.

## 5. SSE streaming run trace (A30)

`POST /v1/agents/run/stream` takes the same body as `/v1/agents/run`
(`message`, optional `budget_tokens`, optional `helper_depth`) and returns
`text/event-stream`.

Events:

1. `run.started`: `run_id` and `max_hops`.
2. `agent.step` for each hop, with `agent`, `name`, `status`, `detail`, and
   `handoff_to`.
3. `run.completed`: the full team result, including the `run_id`, trace,
   handoffs, and audit chain state.
4. `run.error`: if the run fails, for example `helper_depth` above 1.

```bash
curl -N -s -X POST http://127.0.0.1:8000/v1/agents/run/stream \
  -H 'Content-Type: application/json' \
  -H 'X-Ecosphere-Tenant: contoso' -H 'X-Ecosphere-User: u_482' \
  -d '{"message":"I prefer EUR currency."}'
```

```mermaid
sequenceDiagram
    participant C as Client
    participant API as /v1/agents/run/stream
    participant W as Worker thread
    participant T as Bounded team
    C->>API: POST message
    API-->>C: SSE run.started with run_id
    API->>W: start run_team with on_step
    loop each hop
        W->>T: run one agent step
        T-->>W: step record
        W-->>API: queue.step
        API-->>C: SSE agent.step
    end
    W->>T: synthesize answer and audit
    T-->>W: full result
    W-->>API: queue.done
    API-->>C: SSE run.completed with result
```

The stream and the audit/telemetry/trace side effects are real. Limits: the
run is bounded at five hops, checkpoints are still saved, there is no
resumable stream cursor, and no multi-replica event bus is shipped. A proxy
must allow buffered-off responses (`X-Accel-Buffering: no` is set).

## 6. Console tab: Agent ops

The ninth tab, **Agent ops**, holds six small panels:

1. **SSE stream trace**: message, Stream trace button, live step list, final
   answer, and an error state.
2. **Idempotency replay check**: key, message, run twice, and shows run ids
   plus whether the second call was replayed from the key table.
3. **Signed webhooks**: URL, event checkboxes, Register, one-time secret,
   list, Send test, delete, and delivery status or error.
4. **Agent identities**: tenant blueprint, agent select, Issue local token,
   token preview, and Verify result.
5. **A2A**: Load agent card, message, Send A2A message, and the task result.
6. **OTel GenAI**: Load traces and Export traces, with local-only versus
   exported state and a span preview.

All panels keep their state when you switch tabs, like the other console
panels.

## 7. What is not verified

- No live OpenTelemetry collector, Azure Monitor, or vendor backend receives
  spans. `POST /v1/observability/export` is tested with a stub transport, not
  a real collector.
- No external A2A client or official A2A conformance test runs against
  `/a2a`. Push notification configuration is not built.
- No Microsoft Entra Agent ID is provisioned and no Entra-issued token is
  validated. The local HS256 token is a local mechanism.
- No real remote webhook receiver is called in tests. There is no retry queue
  or dead-letter path.
- Idempotency keys are process-local. Multiple API replicas need a shared
  key store or gateway enforcement.
- Live Azure deploy, live Foundry/Search/Cosmos calls, failover, measured cost
  per 1,000 turns, and paying customers are still not verified.
