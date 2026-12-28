# Changelog

All notable changes to Ecosphere are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-12-28

The first supported release of Ecosphere: a governed memory layer and Azure
reference harness for Microsoft Foundry agents.

**Release scope and honesty note.** This release is verified locally with no
Azure account: 222 tests at 99% branch coverage, a 6-scenario eval gate, a docs
check, and a console checked in a real browser. The Azure stack compiles with
zero Bicep errors. A live `azd up`, live Foundry model/embedding/Search calls,
the private-network path, API Management policy evaluation, the Front Door
failover drill, and the cost per 1,000 turns are **not verified yet** — they
need your Azure subscription. See [docs/release-checklist.md](docs/release-checklist.md).

### Added

- **Memory API** (FastAPI, Python 3.12): 17 routes for remember, recall, forget,
  list, audit, export, consolidate, review, purge, knowledge query, usage,
  metrics, MCP, evals, and the console.
- **Four memory types** (session, profile, episode, procedure) with TTL policy
  defaults, key-slot supersede, expiry, consolidation, human review, hard purge
  after a retention window, and secret-like content refusal (`422` + audit).
- **Governance and cost guards**: tenant and user isolation, audit trail for
  every action, daily turn limit and per-user item cap (`429` + audit), data
  export for one user, admin purge with a constant-time token check, optional
  scheduled purge job, and Prometheus metrics.
- **Optional Foundry capabilities** with safe fallbacks: chat model answers for
  recall turns, `text-embedding-3-small` embeddings with a deterministic local
  embedder, and Azure AI Search knowledge retrieval with citations. Any failure
  falls back and leaves the turn alive.
- **MCP endpoint** (`POST /mcp`): seven tools — `remember`, `recall`, `forget`,
  `list_memories`, `chat_turn`, `query_knowledge`, `review_memory`.
- **Product page and console** (React 19 + Vite, bundle served by the API with a
  strict CSP and security headers): hero with an animated globe and a release
  pill, a five-number proof strip, a before/after band, a bento feature grid
  with a sample turn and proof links, a quickstart card with Local/Docker/Azure
  tabs and one-click copy, scroll-driven motion, a live demo, a short FAQ,
  memory and audit tabs, and a one-click eval gate. The page carries Open Graph
  and Twitter card metadata, a skip link, a mobile section nav, and keyboard
  support for the quickstart tabs.
- **Azure reference stack**: 12 Bicep modules + policy baseline and Defender
  templates, `azd` project, optional private networking, API Management gateway,
  Front Door, multi-region Cosmos DB, and the purge job; dev/stage/prod
  parameter files; manual OIDC deploy workflow.
- **Quality gates**: 222 unit and API tests with branch coverage (99%, CI fails
  under 95%), a 6-scenario eval gate in CI, a docs check (Mermaid diagrams,
  local links, SVG assets), a console build with a gzip size budget in CI, and a
  starter Python and TypeScript client.
- **Docs and community files**: README, a docs index, architecture, AZ-305
  mapping, memory design, adoption guide, MCP guide, Foundry agent wiring,
  enterprise baseline, continuity runbook, network guide, six ADRs, a six-phase
  architecture roadmap with HLD and LLD, a LinkedIn launch plan, CONTRIBUTING,
  CODE_OF_CONDUCT, issue and pull request templates, CODEOWNERS, and Dependabot
  config.

### Known limits

- Live Azure deployment is Phase 1 of the roadmap. Everything in Azure is
  compiled and tested with fakes only.
- Quotas and counters are process-local today; a distributed limit is Phase 4.
- The rule-based extractor handles one intent per message; a model extractor
  with shadow mode is Phase 2.
- Audit events are held in the service store, not in a tamper-evident WORM
  store; the hash chain is Phase 3.

## Earlier history

Before 1.0.0 the repo was built in local commits: walking skeleton, memory
depth, enterprise harness, Copilot and improvement-loop wiring, and continuity
options. See `git log` for the full history.

[1.0.0]: https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v1.0.0
