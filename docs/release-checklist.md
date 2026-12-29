# Ecosphere — Release checklist (v1.5.0)

This is the go/no-go list for releasing Ecosphere. It separates two questions:

1. **Is the open-source release ready?** (code, docs, tests, diagrams, package
   version, changelog) — checked here for v1.5.0.
2. **Is your cloud deployment ready?** (live Azure, live Foundry/Search/Cosmos,
   failover, cost) — needs your Azure subscription; run the steps below before
   you call it production.

## 1. Open-source release gates (verified locally, run in CI)

| Gate | Command | Result for v1.5.0 |
| --- | --- | --- |
| Unit + API tests | `(cd src/api && coverage run --branch --source=app -m pytest -q && coverage report --skip-empty --fail-under=95)` | 298 passed, 99% branch coverage |
| Eval gate | `python evals/run_evals.py` | PASS — 6/6, recall accuracy 1.00, stale violations 0 |
| Planner eval gate | `python evals/run_planner_evals.py` | PASS — 12/12 (compute, storage, region, policy flags, refusals) |
| Multi-agent team | `pytest -q tests/test_orchestrator.py` and the Agent team tab | 13 tests pass: roster, routes (memory, plan, blocked), hop budget ≤ 5, handoffs, injection refusal, secret refusal, audit event and counters, per-user isolation, tight budget |
| Context packet | `POST /v1/memory/context` via the Context tab or tests | budget bar, dropped item with reason, hash changes with budget, read-only + audited (covered by `tests/test_context_packet.py`; checked in the browser on v1.4.0) |
| Docs check | `python scripts/check_docs.py` | 9 Mermaid diagrams, local links, 3 SVG assets — ok |
| ROI calculator | `python -m pytest src/api/tests/test_roi_calculator.py -q` | 8 passed — formulas, clamps, cost side, zero-cost and negative-net cases |
| Docs coverage | `docs/features.md`, `docs/roadmap.md`, `docs/vision-and-goals.md`, `docs/roi-model.md`, `docs/founder-brief.md` | every shipped feature has a row; every roadmap item has an ID and exit gate |
| Agent-readable assets | `pytest -q tests/test_discoverability.py` | 8 passed — llms.txt links resolve, AGENTS.md commands, skills, MCP config JSON, compose path, Makefile tabs |
| One-command start | `docker compose up --build` (needs Docker) | not run in this environment; `compose.yaml` build path and Dockerfile checked by the test above |
| Bicep compile | `bicep build infra/bicep/main.bicep --stdout > /dev/null` (plus policy, Defender, and `build-params` for dev/stage/prod) | 0 errors |
| Version consistency | `pytest -q tests/test_release.py` | API, package, console, OpenAPI spec, and `azure.yaml` all report 1.5.0 |
| Console build and size budget | `cd src/api/console-ui && npm ci && npm run build && npm run budget` | JS 85.9 kB / 110 kB gzip, CSS 8.4 kB / 15 kB gzip |
| Console in a browser | open `/`, run the full demo, Agent team tab (memory, plan, secret, injection runs; handoff replay; copy), memory and audit tab (verify chain), Cloud planner (build, approve, reject), Context (preview, tight budget, secret refusal, copy), eval gate | checked on v1.4.0 |
| Repo hygiene | CONTRIBUTING, CODE_OF_CONDUCT, issue and PR templates, CODEOWNERS, Dependabot, `.editorconfig`, docs index | present |
| Secrets | no token or key in the tree; `.env` ignored | checked |

CI (`.github/workflows/ci.yml`) runs the tests, the coverage floor, the eval
gate, the planner eval gate, the docs check, YAML and script syntax checks, the
Bicep compiles, and the console build with its size budget on every push and
pull request.

## 2. Cloud deployment gates (yours to run before production)

These are **not verified** in the v1.4.0 release because no Azure credentials
were available. Run them in your subscription and record the results.

- [ ] `azd auth login`, `azd env new ecosphere-dev`, `azd up` succeeds.
- [ ] `/healthz` on the deployed URL reports `answer_mode` and `embedding_mode`
      as expected and `store: cosmos`.
- [ ] Smoke test: remember, recall in a new session, supersede, forget, secret
      refusal (`422`), one MCP `tools/list`, one knowledge query if Search is on.
- [ ] Foundry model answer (`answer_source: model`) and embedding
      (`content_vector` set) work with managed identity.
- [ ] Private network profile (`deployPrivateNetwork = true`,
      `allowPublicDataAccess = false`) blocks public data access.
- [ ] API Management gateway validates Entra ID tokens, injects tenant/user
      headers, and enforces rate limits.
- [ ] Purge job (`deployPurgeJob = true`) runs and logs HTTP 200.
- [ ] Restore drill from `docs/continuity.md`; record the measured RTO (target
      ≤ 1 hour) in the runbook.
- [ ] Back up the data, deploy a broken revision, roll back to the last good
      revision, and confirm health.
- [ ] Load test (`scripts/load_test.py`) on stage: record p50/p95/p99 and error
      rate; compare with the latency targets in the README.
- [ ] Cost window (for example 1,000 turns): record cost per 1,000 turns and
      the assumptions (answer mode, embedding mode, knowledge on/off).
- [ ] Front Door failover (two regions) if you sell multi-region service-level
      targets; record RPO/RTO.
- [ ] Set `ECOSPHERE_DAILY_TURN_LIMIT`, `ECOSPHERE_MAX_ITEMS_PER_USER`, and
      `ECOSPHERE_ADMIN_TOKEN`; keep `/metrics`, `/v1/memory/export`, and
      `/v1/admin/purge` off the public internet.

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

- **Code:** revert the release commit and redeploy; the API is stateless, so a
  redeploy of the previous image is safe. A Cosmos DB schema change must be
  additive so old and new code can run side by side.
- **Tag:** delete the bad GitHub Release and tag, then re-tag the fixed commit.
- **Data:** Cosmos DB continuous backup (restore procedure in
  `docs/continuity.md`). Never hard-purge data to "fix" a bad deploy.

## 5. Supported versions

| Version | Status |
| --- | --- |
| 1.4.x | Supported — current release |
| 1.3.x | Supported — security and bug fixes only |
| 1.2.x | Supported — security and bug fixes only |
| 1.1.x | Supported — security and bug fixes only |
| 1.0.x | Supported — security and bug fixes only |
| < 1.0.0 | Not supported — update to 1.4.x |

Report a vulnerability privately (see [SECURITY.md](../SECURITY.md)).
