# Founder features — the 50 features demanded by the VC swarm

These are the 50 features the 50 VC critics demand. They shipped in v1.7.0 as
catalog rows **F51–F100** (`V01`–`V50`). Each one runs from the console
**VC swarm** tab or from `POST /v1/vc/features/{id}/run`.

- [VC swarm and ranking](vc-swarm.md)
- [ADR 0012](adr/0012-vc-swarm-and-founder-features.md)
- Code: `src/api/app/founder_os.py`, `src/api/app/vc_swarm.py`

## What every feature returns

Every run returns the same envelope:

| Field | Meaning |
| --- | --- |
| `feature` | `id`, `feature_id` (F51–F100), `title`, `category`, `pillar`, `rationale` |
| `headline` | One-line result |
| `summary` | Plain-English meaning and next action |
| `items` | Structured rows (never empty) |
| `metrics` | Flat key/value numbers for the result |
| `artifact` | Optional copy-ready text (script, deck outline, envelope JSON, quote) |
| `assumptions` | Every input or model assumption used |
| `caveat` | Honest limits; never claims unverified Azure, market, or customer proof |

Inputs are passed in `inputs` and every feature has honest defaults, so each
one also works with `{}`. Bad inputs fall back to defaults. Unknown ids return
404.

## Catalog

Demand score and demanding critics are computed live by `POST /v1/vc/critique`.
The table maps each feature to its category, pillar, and what it reads.

### A. Proof and evidence (V01–V05)

| ID | Feature | Pillar | What it does |
| --- | --- | --- | --- |
| V01 | Evidence ledger | P4 | Maps claims to repo evidence and marks each verified locally, counted, or not verified |
| V02 | Claim linter | P4 | Flags risky pitch phrases (production-ready, SOC 2, 99.9%, live Azure) and gives a safer rewrite |
| V03 | Traction snapshot | P6 | Live local counters and item counts next to an honest "paying customers: not verified" |
| V04 | Pillar benchmark scorecard | P4 | Scores P1–P6 out of 10 with the main gap per pillar |
| V05 | Investor objection matrix | P6 | Five hard objections with honest answers and evidence links |

### B. Pricing and ROI (V06–V10)

| ID | Feature | Pillar | What it does |
| --- | --- | --- | --- |
| V06 | Pricing calculator | P6 | Monthly revenue, variable cost, fixed cost, gross profit and margin from inputs |
| V07 | Unit economics view | P6 | Cost per 1,000 turns with live turn count and explicit assumptions |
| V08 | Packaging scenario compare | P6 | Pilot, department, and enterprise shapes side by side |
| V09 | Quote builder | P6 | Copy-ready quote with seats, term, discount; marked not a binding offer |
| V10 | Cost guard audit | P3 | Checks turn limit, item cap, quota counter, and admin token state |

### C. Security and compliance (V11–V15)

| ID | Feature | Pillar | What it does |
| --- | --- | --- | --- |
| V11 | Security questionnaire | P3 | Eight buyer questions with answers, evidence, and gaps |
| V12 | Data residency guard | P3 | Allows EU or US regions only, refuses or corrects a region outside the area |
| V13 | Redaction scanner | P3 | Finds emails, phones, and card-like numbers; returns counts and redacted text |
| V14 | Threat model | P5 | Six threats mapped to controls in code and remaining gaps |
| V15 | Compliance control map | P5 | GDPR, ISO 27001, and SOC 2 readiness map; states no certification is claimed |

### D. Reliability and operations (V16–V20)

| ID | Feature | Pillar | What it does |
| --- | --- | --- | --- |
| V16 | SLO status view | P5 | Local health indicators: audit chain, store, model, knowledge, checkpoints, quota |
| V17 | Incident runbook generator | P5 | Six phases from detect to learn with owners |
| V18 | Backup and restore plan | P5 | RPO 5 min / RTO 1 hour targets and an open drill gap |
| V19 | Rate-limit simulator | P3 | Shows allowed or 429 for a given used/limit pair and remaining turns |
| V20 | Dependency health | P6 | Optional services, active mode, and fallback for each |

### E. Agent governance (V21–V25)

| ID | Feature | Pillar | What it does |
| --- | --- | --- | --- |
| V21 | Agent policy linter | P3 | Checks six agents for role, tool allow-list, credential scope, depth cap |
| V22 | Tool audit report | P5 | Counts agent runs and denied tool calls from the audit chain |
| V23 | Plan approval queue | P3 | Lists pending and decided plan hashes from `cloud.plan.*` events |
| V24 | Eval trend runner | P4 | Runs the memory eval golden set and returns gate, accuracy, scenario results |
| V25 | Agent trace export | P5 | Saved checkpoints plus recent `agents.run` events |

### F. Memory quality (V26–V30)

| ID | Feature | Pillar | What it does |
| --- | --- | --- | --- |
| V26 | Memory quality score | P1 | 0–100 score from confidence, keys, review state, entities, and use |
| V27 | Duplicate memory scanner | P1 | Flags same type+key pairs and high token-overlap pairs |
| V28 | Contradiction scanner | P1 | Flags same-key conflicts and shared-word opposing terms for review |
| V29 | Retention simulator | P1 | Counts active items that expire within N days, by type |
| V30 | Portability envelope | P1 | Versioned export JSON with SHA-256 checksum; accepts an envelope to import (additive, audited) |

### G. Developer experience (V31–V35)

| ID | Feature | Pillar | What it does |
| --- | --- | --- | --- |
| V31 | Quickstart generator | P2 | Five real curl calls including the VC swarm and a feature run |
| V32 | API capability map | P2 | Groups live OpenAPI paths by area; cannot drift from the code |
| V33 | SDK snippet generator | P2 | Python and TypeScript remember/recall snippets |
| V34 | Curl collection | P2 | Seven commands in one bash script with tenant and user headers |
| V35 | Error catalog | P2 | Eight status codes with meaning and next action |

### H. Enterprise sales (V36–V40)

| ID | Feature | Pillar | What it does |
| --- | --- | --- | --- |
| V36 | Pilot plan generator | P6 | 30-day default plan with weekly milestones and one success metric |
| V37 | Buyer brief generator | P6 | CTO, CISO, CFO, or VP AI one-pager with pain, proof, next step, and unverified list |
| V38 | Security review pack | P3 | Present artifacts and real gaps: SBOM, pen test, SOC 2 / ISO report |
| V39 | Procurement checklist | P6 | DPA, subprocessors, SLA, pricing sheet, restore drill, and more |
| V40 | ROI brief | P6 | Staff and audit time saved minus license cost, payback, and 12-month ROI from assumptions |

### I. Growth and distribution (V41–V45)

| ID | Feature | Pillar | What it does |
| --- | --- | --- | --- |
| V41 | Positioning statement | P6 | For / category / unlike / proof paragraph for a segment |
| V42 | Launch checklist | P6 | Eleven launch assets checked as files, with missing items named |
| V43 | Content calendar | P2 | 14 days of topics, each tied to a repo artifact |
| V44 | Integration directory | P2 | Six clients with config artifact path and honest proof status |
| V45 | Partner delivery kit | P6 | Five-step engagement path with a reusable artifact |

### J. Product UX and operations (V46–V50)

| ID | Feature | Pillar | What it does |
| --- | --- | --- | --- |
| V46 | Demo script | P2 | Nine-step path across all seven console tabs |
| V47 | Onboarding checklist | P2 | Seven checks with done state and the next setting for each |
| V48 | Accessibility audit | P2 | Static checks (CSP, skip link, keyboard tabs, reduced motion, live regions); flags missing screen-reader audit |
| V49 | Mobile QA checklist | P2 | Phone checks from CSS and browser plus the open touch-target gap |
| V50 | Pitch deck outline | P6 | Twelve slides including a proof slide and an honest gap slide |

## Coverage rule

Every feature is demanded by at least one critic. `tests/test_vc_swarm.py`
fails if a feature loses its last demand, if a critic does not have exactly
two valid demands, or if a feature id drifts from `V01`–`V50`. The top feature
for a focus can change; the full coverage rule cannot.

## Honest limits

- These features do **not** verify live Azure, cost per 1,000 turns, customer
  traction, retention, market size, or certifications.
- Money and time-saved outputs are assumption-driven models, not measured
  results.
- Some outputs are advisory drafts (pitch deck, buyer brief, content calendar)
  and need a human edit before external use.
- V30 import is additive and writes memory items plus a `memory.import` audit
  event for the calling user. It does not overwrite or delete existing items.
