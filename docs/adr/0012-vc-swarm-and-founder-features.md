# ADR 0012 — VC critic swarm and 50 founder features

- **Status:** Accepted
- **Date:** 2026-12-29
- **Release:** v1.7.0
- **Related:** ADR 0010 (multi-agent orchestrator), ADR 0011 (runtime hardening), [docs/vc-swarm.md](../vc-swarm.md), [docs/founder-features.md](../founder-features.md)

## Context

The product has strong local proof (tests, evals, audit chain, bounded agent
team) but no structured criticism loop. The founder ask was direct: at least
50 agents acting as venture capitalists, criticizing the product, then the top
50 features that follow from their criticism, implemented and runnable.

A VC critic is not a new runtime agent with tools. It is a fixed persona with
a lens, a fund archetype, a severity, a conviction, one sharp criticism, and
two feature demands. The review must be deterministic, fast, isolated per
tenant and user, and honest about what is not verified.

## Decision

1. **`src/api/app/vc_swarm.py`** holds 50 critics (`C01`–`C50`). Each has
   `lens`, `fund`, `severity` (high/medium/low), `conviction` (0.5–1.0),
   `criticism` (at least 40 characters), and exactly two demands (`V01`–`V50`).
   Every one of the 50 features is demanded by at least one critic.
2. **Ranking:** feature demand score = sum over demanding critics of
   `severity weight (high 3, medium 2, low 1) × conviction`. A non-empty
   `focus` string boosts matching critics by 1.5× (match on name, fund, lens,
   criticism, or demands). Ties sort by demand count, then feature id.
3. **`src/api/app/founder_os.py`** holds the 50 features (`V01`–`V50`, catalog
   rows `F51`–`F100`). Each is a deterministic handler that reads local product
   state (memory items, audit chain, counters, limits, checkpoints, repo
   files, eval gate, live route map) and returns `headline`, `summary`, `items`,
   `metrics`, optional `artifact`, `assumptions`, and `caveat`.
4. **Routes:** `GET /v1/vc/swarm`, `POST /v1/vc/critique`,
   `GET /v1/vc/features`, `POST /v1/vc/features/{feature_id}/run`. Unknown
   features return 404. Identity stays header-based per tenant and user.
5. **Audit and counters:** every critique writes one `vc.swarm.run` audit
   event (no memory content), increments `vc_swarm_runs`, and adds 50 to
   `vc_critic_reviews`. Feature runs write no audit event except the features
   that already act on memory (`V30` import writes `memory.import`).
6. **No model and no cloud call.** Criticisms are deterministic templates tied
   to live local state. The swarm is a criticism engine, not market research.
   It never claims revenue, customers, certifications, market size, or a live
   Azure result.

## Consequences

- A founder can press one button in the console and get 50 named criticisms
  plus a ranked 50-feature backlog with a working Run button per row.
- The API surface grows by four routes (29 OpenAPI paths, 30 routes including
  the console page), and the console gains a seventh tab, "VC swarm".
- Coverage and release gates grow with the new module and tests (17 new tests
  in `tests/test_vc_swarm.py`; total 333).
- Some features are advisory by design (ROI, pricing, pilot plan, pitch deck).
  They show assumptions and the unverified list on every output.
- Adding a critic or feature is a one-line table change, and the tests fail if
  a feature loses its last demand or an id drifts from `V01`–`V50`.
- **Not verified:** live Azure deployment, measured cost per 1,000 turns,
  certifications, customer traction, market size, and whether real investors
  agree with these 50 personas.
