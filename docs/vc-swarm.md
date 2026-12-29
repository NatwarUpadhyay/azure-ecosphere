# VC critic swarm — 50 agents, 50 demands, 50 runnable features

The console has a seventh tab, **VC swarm**. Press **Run 50 critics** and 50
venture-capital critic agents review the product from live local state. Each
critic gives one sharp criticism and demands two features. The swarm ranks the
50 demanded features by weighted demand, and every row has a **Run** button
that calls the real API.

- [Founder features (V01–V50, catalog F51–F100)](founder-features.md)
- [ADR 0012](adr/0012-vc-swarm-and-founder-features.md)
- Code: `src/api/app/vc_swarm.py`, `src/api/app/founder_os.py`

## How a critic works

Every critic is a fixed record:

| Field | Meaning |
| --- | --- |
| `id` | `C01`–`C50` |
| `name` | Persona name (fictional) |
| `fund` | Fund archetype and city |
| `lens` | The one thing this critic cares about most |
| `severity` | `high` (weight 3), `medium` (2), `low` (1) |
| `conviction` | 0.5–1.0 confidence in the criticism |
| `criticism` | One specific criticism, at least 40 characters |
| `demands` | Exactly two feature ids from `V01`–`V50` |

The swarm is **not** 50 language-model calls. It is a deterministic criticism
engine: fast, free, testable, and isolated per tenant and user. A real model
can later rewrite the wording, but the roster, demands, and ranking stay stable.

### Ranking

```
demand_score(feature) = SUM over demanding critics of
    severity_weight[c.severity] × c.conviction × (1.5 if focus matches c else 1.0)
```

Ties sort by demand count, then feature id. With an empty `focus`, C50
"traction" is not boosted; `focus: "traction"` boosts C50 and raises the score
of its demands (`V03`, `V50`). The response includes `focus_matches` and marks
each critic with `focus_match: true`.

### Live inputs

The verdict and the features read real local state:

- active and total memory items, audit event count, audit hash chain validity
- process counters and limits (daily turn limit, item cap)
- answer mode (model or deterministic), knowledge on/off, checkpoint store
- API route count from the live OpenAPI schema
- checkpoint run list, eval golden set, repo docs and files

The verdict names the top demands and states what is **not verified**: live
Azure deploy, measured cost, certifications, paying customers, and market size.

## API

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/v1/vc/swarm` | Roster of 50 critics, weights, ranking rule, caveat |
| POST | `/v1/vc/critique` | Body `{ "focus": "optional text" }`; runs all 50 critics, returns verdict, 50 reviews, 50 ranked features |
| GET | `/v1/vc/features` | The 50-feature catalog (`V01`–`V50`, `F51`–`F100`) |
| POST | `/v1/vc/features/{feature_id}/run` | Body `{ "inputs": { ... } }`; runs one feature, returns headline, summary, items, metrics, optional artifact, assumptions, caveat |

Identity uses the same gateway-injected headers as every route:
`X-Ecosphere-Tenant` and `X-Ecosphere-User`.

### Example

```bash
curl -s -X POST http://localhost:8000/v1/vc/critique \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" -d '{"focus":"security"}'

curl -s -X POST http://localhost:8000/v1/vc/features/V12/run \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"inputs":{"residency":"EU","region":"eastus"}}'
```

The second call returns `Refused: EU data in eastus (use swedencentral)`.

## Audit and counters

Each critique writes one audit event for that tenant and user:

```json
{"event": "vc.swarm.run", "run_id": "vcs_…", "critics": 50, "focus": "security",
 "top_feature": "V15", "high_severity": 21}
```

No memory content is copied into the event. Counters increment:
`vc_swarm_runs` by 1 and `vc_critic_reviews` by 50. Both appear in
`GET /v1/usage` and `/metrics`. The audit chain stays valid and can be checked
with `GET /v1/memory/audit/verify`.

## Console

The **VC swarm** tab has:

- a focus field and **Run 50 critics** button
- a verdict card with run id, severity count, and focus matches
- the 50 ranked features, each with a **Run** button and an inline result panel
  (headline, metrics, up to 12 items, artifact, assumptions, caveat)
- 50 critic cards with severity, conviction, fund, lens, criticism, and two
  demand chips that run the demanded feature
- **Show top 12 / Show all 50** toggle, plus focus match highlight

The panel uses the same strict CSP, no inline scripts or styles, no CDN, and
stacked phone layout at 760 px and below.

## Limits and honest caveats

- Critic names, funds, criticisms, and demands are **personas written for this
  repo**. They are not real investors and no real investor has reviewed this.
- Scores rank the demands inside this catalog. They are not market evidence.
- Feature outputs that use money, time saved, or conversion are **models with
  assumptions**, not measured customer results.
- `V38` security review pack, `V39` procurement checklist, `V48` accessibility
  audit, and `V49` mobile QA checklist list real gaps on purpose.
- **Not verified:** live Azure deployment, measured cost per 1,000 turns,
  certifications, paying customers, retention, market size.
- The swarm is not a substitute for customer interviews. Use it to prepare for
  them, and keep the gap list in the pitch.

## Tests

`tests/test_vc_swarm.py` has 17 tests: roster size and coverage (every feature
demanded at least once), catalog metadata, HTTP critique with ranking, focus
boost, audit and counters, per-user isolation, validation, all 50 feature runs
with defaults, fallback on bad inputs, 404 for unknown feature, pricing/quotes/
ROI math, residency guard, redaction, memory quality scans, portability export
and import, approval queue, policy lint, eval gate, trace export, rate-limit
simulation, ops and sales outputs, and OpenAPI/version checks.
