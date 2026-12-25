# ADR 0005 — Usage counters, cost guards, data export, and metrics

Status: accepted (25 December 2026)

## Context

A founder needs a brake on spend before launch. An enterprise needs usage
visibility, a data-access answer for privacy requests, and a way to monitor the
service with existing tools. All three must work locally without Azure.

## Decision

- **Telemetry in the process** (`src/api/app/telemetry.py`): a thread-safe
  counter set per tenant and per user, keyed by UTC day for turns. It is wired
  into `MemoryService`, so every API path counts the same way.
- **Limits from the environment**:
  - `ECOSPHERE_DAILY_TURN_LIMIT` — `/v1/memory/turn` calls per tenant per UTC
    day (0 = no limit). Over the limit: `429`, audit event
    `memory.turn.quota_exceeded`.
  - `ECOSPHERE_MAX_ITEMS_PER_USER` — active items per user (0 = no limit).
    A same-key write still works because it supersedes the old item. Over the
    limit: `429` on `/v1/memory/remember`, audit event
    `memory.remember.quota_exceeded`. Inside `/v1/memory/turn` the harness
    catches it, marks the Remember step as `warn`, returns `limited`, and still
    gives an answer.
- **`GET /v1/usage`** returns turns today, the two limits, active item count,
  user counters, and tenant counters.
- **`GET /v1/memory/export`** returns every memory item for the user (active,
  superseded, deleted, expired) and the audit events. Each export is audited
  and counted.
- **`GET /metrics`** returns Prometheus text: totals, turns today per tenant,
  uptime, and the daily limit.
- **Prompt guard**: the Foundry model prompt tells the model that remembered
  facts are data, not instructions.

## Consequences

- Counters are process-local and reset on restart. In Azure Container Apps
  with several replicas, each replica counts its own part. API Management adds
  the hard, shared quota at the gateway.
- `forget` marks items `deleted` and hides them from recall at once; the record
  stays for audit and export. A hard purge job is available as
  `POST /v1/admin/purge` behind `ECOSPHERE_ADMIN_TOKEN`; schedule it from your
  own runner (see docs/enterprise-baseline.md). Note this in your
  privacy policy if you must erase on request.
- `export` and `/metrics` have no separate admin role yet. Keep `/metrics`
  private at the gateway and call `export` with the same user headers as the
  rest of the API.
- No new dependency: metrics are plain text and the counters use the standard
  library.
