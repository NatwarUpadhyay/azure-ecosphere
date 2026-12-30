# Ecosphere — Release checklist (v2.0.0)

This is the go/no-go list for releasing Ecosphere. It separates two questions:

1. **Is the open-source release ready?** (code, docs, tests, diagrams, package
   version, changelog) — checked here for v2.0.0.
2. **Is your cloud deployment ready?** (live Azure, live Foundry/Search/Cosmos,
   failover, cost) — needs your Azure subscription; run the steps below before
   you call it production.

## 1. Open-source release gates (verified locally, run in CI)

| Gate | Command | Result for v2.0.0 |
| --- | --- | --- |
| Unit + API tests | `(cd src/api && coverage run --branch --source=app -m pytest -q && coverage report --skip-empty --fail-under=95)` | 355 passed, 97% branch coverage |
| Eval gate | `python evals/run_evals.py` | PASS — 6/6, recall accuracy 1.00, stale violations 0 |
| Planner eval gate | `python evals/run_planner_evals.py` | PASS — 12/12 (compute, storage, region, policy flags, refusals) |
| Multi-agent team | `pytest -q tests/test_orchestrator.py` and the Agent team tab | 13 tests pass: roster, routes (memory, plan, blocked), hop budget ≤ 5, handoffs, injection refusal, secret refusal, audit event and counters, per-user isolation, tight budget |
| Agent runtime (N6–N10) | `pytest -q tests/test_agent_runtime.py` and the Agent team tab | 18 tests pass: model synthesis with a fake model, fallback to `warn`, blocked-route skip, parallel fan-out timing and order, file checkpoint crash-and-resume, HTTP runs list/resume, helper depth 1 and recursion refusal, tool allow-list denial, unknown agent/tool, tool-check endpoint |
| Interoperability and operations (A24–A27, A30) | `pytest -q tests/test_platform.py` and the Agent ops tab | 14 tests pass: idempotency replay/conflict/validation, webhook signing/filter/delivery/limits/isolation, local agent tokens and expiry, A2A card/send/stream/tasks-get/errors, SSE started/step/completed/error, OTLP trace shape and export success/failure/local-only |
| Frontend unit tests | `cd src/api/console-ui && npm run test:coverage` | 66 passed in 9 files; Vitest + Testing Library + jsdom; 70% thresholds for statements, branches, functions, lines; all 9 panels including Architecture and Agent ops, landing, pitch sections, API client, app tabs |
| Pitch and pricing surface | `pytest -q tests/test_release.py` and the landing page | pitch, customers, pricing tiers, 7-step agent loop, tool loop marked R14, fork guide and ATS keywords; pricing page states it is unvalidated with zero paying customers |
| Architecture swarm | `pytest -q tests/test_arch_swarm.py` and the Architecture tab | 7 tests pass: 60 agents in 12 disciplines of 5 cover all 30 demands, 25 shipped / 5 proposed split, shipped paths exist, ranking order, focus boost, audit `arch.swarm.run` and counters, isolation, validation, 42 OpenAPI paths, docs and panel wiring |
| VC swarm and founder features | `pytest -q tests/test_vc_swarm.py` and the VC swarm tab | 17 tests pass: 50 critics cover all 50 features, ranked critique, focus boost, audit `vc.swarm.run` and counters, isolation, all 50 feature runs, bad-input fallback, 404 unknown feature, pricing/quotes/ROI math, residency guard, redaction, memory scans, portability export/import, approval queue, policy lint, eval gate, trace export, rate-limit simulation, OpenAPI/version |
| Context packet | `POST /v1/memory/context` via the Context tab or tests | budget bar, dropped item with reason, hash changes with budget, read-only + audited (covered by `tests/test_context_packet.py`) |
| Docs check | `python scripts/check_docs.py` | 41 Mermaid diagrams, 300 local links, 3 SVG assets — ok |
| ROI calculator | `python -m pytest src/api/tests/test_roi_calculator.py -q` | 8 passed — formulas, clamps, cost side, zero-cost and negative-net cases |
| Docs coverage | `docs/features.md`, `docs/roadmap.md`, `docs/vision-and-goals.md`, `docs/roi-model.md`, `docs/founder-brief.md` | every shipped feature has a row (F1–F112); every roadmap item has an ID and exit gate; N6–N10, R17–R22 marked shipped |
| Agent-readable assets | `pytest -q tests/test_discoverability.py` | 8 passed — llms.txt links resolve, AGENTS.md commands, skills, MCP config JSON, compose path, Makefile tabs |
| One-command start | `docker compose up --build` (needs Docker) | not run in this environment; `compose.yaml` build path and Dockerfile checked by the test above |
| Bicep compile | `bicep build infra/bicep/main.bicep --stdout > /dev/null` (plus policy, Defender, and `build-params` for dev/stage/prod) | 0 errors |
| Version consistency | `pytest -q tests/test_release.py` | API, package, console, OpenAPI spec, and `azure.yaml` all report 2.0.0 |
| Console build and size budget | `cd src/api/console-ui && npm ci && npm run build && npm run budget` | JS 102.0 kB / 110 kB gzip, CSS 10.3 kB / 15 kB gzip |
| Console in a browser | open `/`, check the Pitch, Customers, Pricing, Agent loop, and For students sections; Agent ops tab: stream a trace, replay one idempotency key twice, register and test a webhook, issue and verify an agent token, load the A2A card and send a message, load and export OTel traces; check idle, running, success, local-only, and error states; Architecture tab: run 60 architects, see 25 shipped / 5 proposed demands; other tabs keep state | checked in a real browser on v2.0.0 |
| Repo hygiene | CONTRIBUTING, CODE_OF_CONDUCT, issue and PR templates, CODEOWNERS, Dependabot, `.editorconfig`, docs index | present |
| Secrets | no token or key in the tree; `.env` ignored | checked |

CI (`.github/workflows/ci.yml`) runs the tests, the coverage floor, the eval
gate, the planner eval gate, the docs check, YAML and script syntax checks, the
Bicep compiles, and the console build with its size budget on every push and
pull request.

## 2. Cloud deployment gates (yours to run before production)

These are **not verified** in the v2.0.0 release because no Azure credentials
were available. Run them in your subscription and record the results.

- [ ] `azd auth login`, `azd env new ecosphere-dev`, `azd up` succeeds.
- [ ] `/healthz` on the deployed URL reports `answer_mode` and `embedding_mode`
      as expected, `store: cosmos`, and the checkpoint mode.
- [ ] Smoke test: remember, recall in a new session, supersede, forget, secret
      refusal (`422`), one MCP `tools/list`, one knowledge query if Search is on.
- [ ] Foundry model answer (`answer_source: model`) on `/v1/memory/turn` and on
      `/v1/agents/run` synthesis with managed identity.
- [ ] Agent team on Azure: `GET /v1/agents/team`, one memory run, one plan run
      with `parallel` fan-out, `helper_depth: 1`, one tool-check denial, and one
      checkpoint resume with `ECOSPHERE_CHECKPOINT_DIR` on durable storage.
- [ ] Private network profile (`deployPrivateNetwork = true`,
      `allowPublicDataAccess = false`) blocks public data access.
- [ ] API Management gateway validates Entra ID tokens, injects tenant/user
      headers, and enforces rate limits.
- [ ] Agent interoperability and operations on Azure: stream
      `POST /v1/agents/run/stream` through Front Door and API Management with
      buffering off; check an `Idempotency-Key` replay across two API replicas
      (a shared key table or gateway rule is required); deliver a signed
      webhook to a real HTTPS receiver and verify the HMAC; provision Entra
      Agent ID blueprint and agent identities in the tenant and verify an
      Entra-issued token (local HS256 tokens are not enough); run an external
      A2A client against `/a2a`; export OTLP traces to a real collector or
      Azure Monitor and confirm spans arrive.
- [ ] Purge job (`deployPurgeJob = true`) runs and logs HTTP 200.
- [ ] Restore drill from `docs/continuity.md`; record the measured RTO (target
      ≤ 1 hour) in the runbook.
- [ ] Back up the data, deploy a broken revision, roll back to the last good
      revision, and confirm health.
- [ ] Load test (`scripts/load_test.py`) on stage: record p50/p95/p99 and error
      rate; compare with the latency targets in the README.
- [ ] Cost window (for example 1,000 turns): record cost per 1,000 turns and
      the assumptions (answer mode, embedding mode, knowledge on/off, whether
      the agent team synthesizer model is on).
- [ ] Front Door failover (two regions) if you sell multi-region service-level
      targets; record RPO/RTO.
- [ ] Set `ECOSPHERE_DAILY_TURN_LIMIT`, `ECOSPHERE_MAX_ITEMS_PER_USER`,
      `ECOSPHERE_ADMIN_TOKEN`, and (for file checkpoints) `ECOSPHERE_CHECKPOINT_DIR`;
      keep `/metrics`, `/v1/memory/export`, `/v1/admin/purge`, and `/v1/agents/runs`
      off the public internet until gateway auth is in front.

## 3. Release steps

1. Confirm every gate in section 1 passes on `main`.
2. Update the version in one place set: `src/api/app/main.py`,
   `src/api/app/__init__.py`, `src/api/pyproject.toml`,
   `src/api/console-ui/package.json` (+ lock), `azure.yaml`,
   `agents/knowledge-agent/ecosphere-tools.openapi.yaml`, and the README.
3. Move the changelog entry from `Unreleased` to the release date in
   `CHANGELOG.md`.
4. Commit, tag `vX.Y.Z` on the release commit, push the tag, and create the
   GitHub Release from the changelog entry. If a later fix lands in the same
   release, move the tag to the new commit and refresh the release notes so the
   tag, the notes, and the test counts agree.
5. If the console source changed, rebuild (`cd src/api/console-ui && npm run
   build`) and commit the bundle in `src/api/app/console/`.

## 4. Rollback

- **Code:** revert the release commit and redeploy; the API is stateless except
  for the checkpoint store, so a redeploy of the previous image is safe. A
  Cosmos DB or checkpoint schema change must be additive so old and new code
  can run side by side.
- **Tag:** delete the bad GitHub Release and tag, then re-tag the fixed commit.
- **Data:** Cosmos DB continuous backup (restore procedure in
  `docs/continuity.md`). Never hard-purge data to "fix" a bad deploy.

## 5. Supported versions

| Version | Status |
| --- | --- |
| 2.0.x | Supported — current release |
| 1.9.x | Supported — security and bug fixes only |
| 1.8.x | Supported — security and bug fixes only |
| 1.7.x | Supported — security and bug fixes only |
| 1.6.x | Supported — security and bug fixes only |
| 1.5.x | Supported — security and bug fixes only |
| 1.4.x | Supported — security and bug fixes only |
| 1.3.x | Supported — security and bug fixes only |
| 1.2.x | Supported — security and bug fixes only |
| 1.1.x | Supported — security and bug fixes only |
| 1.0.x | Supported — security and bug fixes only |
| < 1.0.0 | Not supported — update to 2.0.x |

Report a vulnerability privately (see [SECURITY.md](../SECURITY.md)).
