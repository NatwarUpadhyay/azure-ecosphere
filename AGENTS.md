# AGENTS.md — read this before you change the repo

You are an AI coding agent working in **Ecosphere**: governed memory, context
engineering, guardrails, evals, and a tamper-evident audit trail for Azure AI
agents (Microsoft Foundry), as an open-source (MIT) Python FastAPI service
with a React console and 12 Bicep modules.

**Fastest useful thing you can do:** run the local demo and the tests, then
ask the user what they want to add. If the user wants their own agent to use
Ecosphere memory, point them to `skills/ecosphere-memory/SKILL.md`,
`integrations/mcp/`, and `docs/mcp.md`.

## Commands (run from the repo root)

```bash
python -m venv .venv && .venv/bin/pip install -r src/api/requirements-dev.txt   # first time only
make demo        # API + console at http://localhost:8000 (in-memory, no Azure needed)
make test        # 373 tests (backend) with a 95% branch-coverage gate
cd src/api/console-ui && npm test  # 73 frontend tests (Vitest + Testing Library)
make evals       # memory eval gate (6/6) + planner eval gate (12/12)
make docs        # Mermaid, local links, SVG check
make console     # npm ci + build + gzip size budget (JS 110 kB, CSS 15 kB)
docker compose up --build   # or: make up
```

MCP endpoint: `POST http://localhost:8000/mcp` with headers
`X-Ecosphere-Tenant` and `X-Ecosphere-User`.

## Repo map

| Path | What lives there |
| --- | --- |
| `src/api/app/main.py` | FastAPI routes (48) and security headers; SSE, A2A, identity, webhook, and observability wiring |
| `src/api/app/idempotency.py`, `webhooks.py`, `agent_identity.py`, `a2a.py`, `otel.py` | `Idempotency-Key` middleware, signed webhook registry, local agent tokens, A2A card/JSON-RPC helpers, OTLP GenAI JSON traces |
| `src/api/app/orchestrator.py` | Six-agent team: policy, router, memory, context, planner, synthesizer; `GET /v1/agents/team`, `POST /v1/agents/run` |
| `src/api/app/service.py` | Memory lifecycle: remember, recall (with `consume=False` preview), forget, consolidate, context preview, planner, approval |
| `src/api/app/harness.py` | One bounded turn: receive → extract → remember → recall → knowledge → answer |
| `src/api/app/context_packet.py` | Context packet: assembly order, token budget, drops, SHA-256 hash |
| `src/api/app/planner.py` | Deterministic intent-to-cloud planner (rules, catalog, Bicep params) |
| `src/api/app/learn.py` | Seventeen learning labs (AZ-305, AZ-104 prerequisite, and two AZ-305 case studies), the timed mock scenario, the weak-area tracker, and the setup simulator (findings, alternatives, modeled cost, sales summary) |
| `src/api/app/audit.py`, `audit_chain.py` | Audit log with per-tenant SHA-256 hash chain |
| `src/api/app/mcp.py` | MCP JSON-RPC endpoint, eight tools |
| `src/api/app/store.py`, `store_cosmos.py` | Store protocol; in-memory and Cosmos DB adapters |
| `src/api/tests/` | Tests; `test_release.py` enforces version, changelog, checklist, CI content |
| `src/api/console-ui/` | React 19 + Vite product page and console; built bundle committed in `src/api/app/console/`. Tabs stay mounted once visited; `components/LearnPanel.jsx` is the Learn & labs tab and `components/OpsPanel.jsx` is the Agent ops tab |
| `evals/` | Golden sets and runners for memory and planner gates |
| `infra/bicep/` | Azure reference stack, policy baseline, Defender, dev/stage/prod params |
| `scripts/` | `check_docs.py`, `load_test.py`, `roi_calculator.py` |
| `docs/` | Start at `docs/README.md`. Vision, features, roadmap, ROI, ADRs, `multi-agent.md`, `architecture-next.md` (next 60 changes) |

## Ground rules (do not skip)

1. **Read first:** `docs/vision-and-goals.md`, `docs/features.md`,
   `docs/roadmap.md`. Every new feature needs a pillar (P1–P6), a row in
   `features.md`, and an ROI lever when it saves money or time.
2. **Be honest.** Live Azure (`azd up`, Foundry, Search, Cosmos vector,
   failover, cost per 1,000 turns), live Entra Agent ID, external A2A
   conformance, real webhook receivers, and a live OpenTelemetry collector are
   **not verified**. Never move 🟡 to ✅ without a real run. Never invent prices
   or customer results.
3. **Never store or print secrets or tokens.** `looks_sensitive` refuses
   secret-like input; keep it that way. Do not write tokens into files or
   commits.
4. **No unrequested deploys.** Do not run `azd up`, `az deployment`, or any
   destructive or production command unless the user asks.
5. **Security and console rules:** strict CSP (no inline scripts or styles, no
   CDN), respect `prefers-reduced-motion`, keep the bundle inside the gzip
   budget, never trust identity from the request body.
6. **Deterministic first.** Rules answer before a model. Same input, same plan
   hash, same context hash.
7. **Tests and gates:** add tests for changed logic. Run `make test` (or the
   focused test file), `make evals`, `make docs`, and `make console` when the
   UI changes. The change is not done until the gates pass.
8. **Release steps** (only when asked to release): bump the version in the API,
   package, console, OpenAPI spec, and `azure.yaml`; add a `CHANGELOG.md`
   entry; update `README.md`, `docs/release-checklist.md`, `SECURITY.md`, and
   the console screenshots; run the full gate list; commit with the footer
   `🤖 Generated with Freebuff` / `Co-Authored-By: Freebuff <noreply@freebuff.com>`.
9. **Edit existing files before creating new ones.** Prefer small, focused
   diffs. Keep docs short and in simple English (ASD-STE100 style).

## Recipe: add a memory feature

1. Add the method or parameter in `src/api/app/service.py`.
2. Expose it in `src/api/app/main.py` (and `mcp.py` if agents should call it).
3. Add tests under `src/api/tests/`; update `test_mcp.py` if the tool list
   changes.
4. If it changes context assembly, update `context_packet.py` and its tests.
5. Docs: `docs/features.md`, `docs/architecture.md` route list, `CHANGELOG.md`.

## Recipe: add an Azure option to the planner

1. Edit the catalog or rules in `src/api/app/planner.py` (keep
   `PLANNER_VERSION` current).
2. Add a scenario to `evals/planner-golden-set.jsonl` if it is a new
   requirement shape.
3. Run `make evals` and `make test`.
4. Document in `docs/cloud-planner.md`; mark "not in Bicep templates" until a
   module exists.

## Recipe: connect a user's agent to Ecosphere

- MCP: copy the config from `integrations/mcp/` (Claude Desktop, Cursor,
  VS Code) and start the server with `make demo` or `make up`.
- Skill: copy `skills/ecosphere-memory/` into your coding agent's skills
  folder, or point the agent at `llms.txt`.
- Never put real user ids or secrets in shared configs.
