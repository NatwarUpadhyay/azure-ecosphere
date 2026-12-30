# ADR 0015 — Agent interoperability and operations (A24–A27, A30)

- **Status:** Accepted
- **Date:** 2026-12-30
- **Release:** v2.0.0
- **Related:** [Agent interoperability and operations](../agent-interop-and-ops.md),
  [architecture swarm](../architecture-swarm.md), ADR 0014

## Context

The 60-agent architecture swarm in v1.9.0 ranked 30 demands. Ten were
proposed and not built. The five highest-value proposals were:

- **A24:** OpenTelemetry GenAI trace export.
- **A25:** A2A agent-to-agent endpoint.
- **A26:** Entra Agent ID and per-agent identity tokens.
- **A27:** Idempotency keys and signed webhooks.
- **A30:** SSE streaming run trace.

The repo has no Azure credentials, no Entra tenant, no OpenTelemetry collector,
and no external A2A or webhook receiver. Any delivery had to be useful and
testable locally, and had to say plainly what remains unverified.

## Decision

Ship a local, deterministic, testable version of each demand, and keep the
cloud and external-protocol portions as explicit non-claims.

1. **SSE trace:** add an optional `on_step` callback to the team run and a
   `POST /v1/agents/run/stream` route that emits `run.started`, `agent.step`,
   `run.completed`, or `run.error`. Run the team in a worker thread so hops
   stream as they finish. No event bus or resumable stream cursor.
2. **Idempotency keys:** add pure ASGI middleware for mutating `/v1` calls with
   an `Idempotency-Key` header. Store the first 2xx response in process memory
   for 24 hours, keyed by tenant, user, method, path, and key, with a SHA-256
   body fingerprint. Replay with `Idempotent-Replayed: true`; return 409 on a
   body conflict or in-flight duplicate. Skip `/stream` and `/v1/admin`.
3. **Signed webhooks:** add an in-memory registry with up to three receivers
   per user. Registering returns one secret. Deliveries send
   `X-Ecosphere-Signature: t=<unix>,v1=<hex>` with HMAC-SHA256 over
   `<t>.<raw body>`. Dispatch is best effort: one attempt, 3-second timeout,
   no retry queue. HTTPS is required except for localhost.
4. **Agent identity:** add a per-tenant blueprint id and per-agent ids using
   UUIDv5, so ids are stable and deterministic. Issue short-lived local HS256
   tokens carrying the same claims an agent workload token needs (subject,
   agent, tenant, user, blueprint, scope, expiry) and verify them. Treat
   `ECOSPHERE_ENTRA_TENANT_ID` and `ECOSPHERE_ENTRA_BLUEPRINT_APP_ID` as
   labels only; make no Microsoft Graph call.
5. **A2A:** publish a public agent card and add `POST /a2a` with
   `message/send`, `message/stream`, and `tasks/get`. Reuse the existing
   bounded team and checkpoints. Advertise push notifications as false. Call it
   a working A2A-shaped subset, not a certified implementation.
6. **OTel GenAI:** turn team run results into OTLP/HTTP JSON spans with
   `gen_ai.*` attribute names and a bounded per-user trace store. Return the
   payload locally and send it to `<endpoint>/v1/traces` only when configured.
   Do not invent token usage counts.

A ninth console tab, **Agent ops**, exposes all six controls with idle,
running, success, local-only, and error states. Tests cover the new modules,
routes, and panel.

## Consequences

- The five demands move to `shipped` in the architecture swarm catalog:
  25 shipped, 5 proposed (A21, A22, A23, A28, A29).
- API paths rise from 31 to 42. The demo script (V46) rises to 11 steps and
  nine tabs.
- The console bundle rises to about 102.0 kB JS gzip, still below the 110 kB
  budget. Coverage thresholds stay at 70% frontend and 95% backend branch.
- A duplicate request with the same key does not run the team again, so it
  cannot write a second audit row or fire a second webhook for that call.
- **Limits accepted:** keys and webhook registrations are single-process;
  streams are not resumable; webhooks have no retry queue; local agent tokens
  are not Entra tokens; the A2A surface is a subset; OTLP export needs a real
  collector test before production.
- **Not verified:** live Entra Agent ID, external A2A conformance, real
  webhook receivers, multi-replica idempotency, live OTel export, live Azure
  deploy, Foundry/Search/Cosmos calls, failover, cost per 1,000 turns, and
  paying customers. Do not claim them.
