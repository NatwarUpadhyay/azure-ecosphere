# Learning labs, case studies, timed mock, and setup simulator (AZ-304 / AZ-305 study mode)

Ecosphere includes a study mode for Azure design exams and for sales
conversations. It has four parts:

1. **Seventeen labs.** Five check real local state (memory, audit, secret
   refusal, plan approval). Ten are graded design drills: five for the AZ-305
   domains and five **AZ-104 prerequisite** labs (L11–L15). Two are **AZ-305
   case-study practice labs** (L16–L17) with four linked questions each.
2. **A weak-area tracker.** `GET /v1/learn/progress` reads your local lab
   results and lists the exam domains where you have tried a lab but have not
   passed every lab yet. It also names the next lab to try.
3. **One timed mock scenario.** The **Tailwind Health timed mock** has six mixed
   AZ-305 questions and a 15-minute timer. It returns a check for each question
   and a score at the end.
4. **A setup simulator.** It reviews a deployment setup and returns findings
   (vulnerabilities and gaps), better alternative settings, a modeled cost
   change, and a sales summary.

Everything runs locally with no Azure account. No live Azure call, security
scan, or price check is made. Cost figures come from stated unit assumptions
and are **not a quote**.

## Exam facts (checked on Microsoft Learn, January 2027)

| Item | Fact |
| --- | --- |
| AZ-304 Microsoft Azure Architect Design | Retired on 2022-03-31. Replaced by AZ-305. |
| AZ-305 Designing Microsoft Azure Infrastructure Solutions | Live; no retirement date announced. |
| Certification | Microsoft Certified: Azure Solutions Architect Expert needs AZ-305 **and** Azure Administrator Associate (AZ-104). |
| Prerequisites | AZ-104 is required for the certification. AZ-204 helps with application depth but is not required. |
| AZ-305 domains | Identity, governance, monitoring 25–30%; data storage 20–25%; business continuity 15–20%; infrastructure 30–35%. |

Sources: [AZ-304 exam page](https://learn.microsoft.com/en-us/credentials/certifications/exams/az-304),
[AZ-305 exam page](https://learn.microsoft.com/en-us/credentials/certifications/exams/az-305),
[certification page](https://learn.microsoft.com/en-us/credentials/certifications/azure-solutions-architect/).
Microsoft can change rules. Check the official pages before you book.

The short guide for a Medium post is in
[medium-az-304-guide.md](medium-az-304-guide.md).

## Hands-on labs, drills, and case studies

Open the **Learn & labs** console tab, or call the API:

```bash
API=http://localhost:8000
curl -s $API/v1/learn -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482"
curl -s -X POST $API/v1/learn/labs/L06/run \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" -d '{"answer":"zrs"}'
curl -s -X POST $API/v1/learn/labs/L16/run \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"answers":{"Q1":"managed","Q2":"zrs_eu","Q3":"least","Q4":"pe"}}'
curl -s -X POST $API/v1/learn/mock/start \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482"
curl -s -X POST $API/v1/learn/simulate \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" -d '{"scenario":"startup-pilot"}'
```

| Lab | Type | AZ-305 domain | What you do |
| --- | --- | --- | --- |
| L01 Remember, then recall in a new session | hands-on | Data storage | Send a fact, start a new session, recall it. Check passes when one active item exists. |
| L02 Supersede a stale value | hands-on | Data storage | Write the same key again. Check passes when an old item has status `superseded`. |
| L03 Verify the tamper-evident audit chain | hands-on | Identity, governance, monitoring | Do one audited action, then verify the SHA-256 hash chain. |
| L04 Refuse a secret and audit the refusal | hands-on | Identity, governance, monitoring | Try to store `password=hunter2`. Check passes after a 422 refusal is counted. |
| L05 Plan, then approve with a second user | hands-on | Identity, governance, monitoring | Build a plan, then approve it as a different user id. |
| L06 Pick storage for a zone failure | drill | Business continuity | Choose `Standard_ZRS` over LRS, GRS, or GZRS for a zone failure in one region. |
| L07 Keep EU data in the EU | drill | Infrastructure | Choose an EU region (`swedencentral`) for an EU residency requirement. |
| L08 Identity without secrets | drill | Identity, governance, monitoring | Choose managed identity plus RBAC and Key Vault over connection strings or keys. |
| L09 Cap cost for a public demo | drill | Identity, governance, monitoring | Choose turn limits, item caps, replica caps, and scale to zero. |
| L10 Right-size a pilot on a budget | drill | Infrastructure | Choose serverless model, scale-to-zero, LRS, and search off when no failure requirement exists. |
| L11 Assign least-privilege access | drill (AZ-104) | Manage Azure identities and governance | Pick the smallest role and scope for a developer who must restart one web app. |
| L12 Pick the right blob access tier | drill (AZ-104) | Implement and manage storage | Pick the access tier for backups read rarely for 90 days and deleted after. |
| L13 Choose the right compute service | drill (AZ-104) | Deploy and manage Azure compute resources | Pick the service for a small container API that scales to zero with no cluster work. |
| L14 Close the public data path | drill (AZ-104) | Implement and manage virtual networking | Pick private endpoint, private DNS zone, and public access off for one subnet. |
| L15 Alert on a slow service | drill (AZ-104) | Monitor and maintain Azure resources | Pick a metric alert for CPU above 80% for five minutes. |
| L16 Contoso payments: EU regulated service | case-study | Infrastructure (plus identity, data, continuity) | Answer four linked questions about residency, zone failure, least privilege, and a private data path. |
| L17 Fabrikam retail: survive a region outage | case-study | Business continuity (plus identity, data, infrastructure) | Answer four linked questions about multi-region failover, identity, grounded search, and failover tests. |

The five AZ-104 prerequisite labs cover the baseline domains that the architect
exam assumes: identity and governance, storage, compute, networking, and
monitoring. Every lab has a `track` field (`AZ-305` or `AZ-104`), and the console
groups the lab buttons by track.

Lab answers are graded by the local API. The answer key stays on the server and
is not returned by `GET /v1/learn`. Every run writes a `learn.lab.run` audit
event with the lab `kind` and counts `learn_labs_run` and `learn_labs_passed`.

### Case-study labs

L16 and L17 are AZ-305 case-study practice labs. Each has one case story and
four linked design questions that span all four AZ-305 domains. The catalog
shows the story, the questions, and the options, but not the answers or the
explanations.

Send `answers` as a map from question id to option id:

```json
{"answers": {"Q1": "managed", "Q2": "zrs_eu", "Q3": "least", "Q4": "pe"}}
```

- Each question gets one check with `question_id`, `domain`, `item`, `ok`,
  `selected`, `expected`, and `hint`.
- `score` is the percent of questions answered correctly.
- `passed` is true only when all questions are correct.
- A partial answer is graded. The missing question gets an `ok: false` check
  and its hint shows the reason.
- Unknown question ids or option ids return 422. An empty answer map returns
  422 ("Answer at least one question").
- The result returns `expected` as a map of question id to answer after the
  submit, so you can review the correct choices.

## Timed mock scenario

There is one timed mock: **Tailwind Health timed mock**
(`mock-az305-01`). It has six questions across all four AZ-305 domains and a
15-minute (900-second) timer.

- `POST /v1/learn/mock/start` starts a session and returns a `mock_id`, the
  case story, the six questions (without answers or explanations), the time
  limit, `started_at`, and `expires_at`.
- `POST /v1/learn/mock/{mock_id}/submit` takes
  `{"answers": {"Q1": "rbac_ca", ...}}` and returns a `score`, the count of
  correct answers, one check per question (with the selected option, expected
  option, and explanation), `elapsed_seconds`, and a `timed_out` flag.
- Empty answers are graded as 0%. Unknown question ids or option ids return
  422, and a validation error does not close the session.
- A session can be submitted only once. A second submit returns 422 ("already
  submitted"). Start a new mock to try again.
- The server records the start time with its own clock. A submit after
  `expires_at` is still graded but is marked `timed_out: true` in the result
  and the audit event.
- The console shows a countdown timer, submits automatically when the timer
  reaches zero, and shows the score and every question check.
- Mock sessions live in memory and reset when the API restarts. The result is
  practice, not an official Microsoft exam score or pass result.

## Weak-area tracker

`GET /v1/learn/progress` uses this user's `learn.lab.run` audit events. It does
not need a new store. It returns:

- **totals**: `labs_total` (17), `labs_attempted`, `labs_passed`, `pass_rate_pct`.
- **tracks**: per-track counts (`AZ-305` 12 labs, `AZ-104` 5 labs).
- **areas**: one row per track and exam domain with `labs_total`,
  `labs_attempted`, `labs_passed`, `attempts`, `last_passed`, `retry_lab`,
  and `status` (`strong`, `weak`, or `not_started`). A case-study lab counts
  in its primary domain (L16: infrastructure, L17: business continuity).
- **weak_areas**: areas where you tried at least one lab but have not passed
  every lab in the domain. A domain skips one passed lab and one untried lab
  stays weak until both pass; `retry_lab` names the first lab not yet passed.
- **untried_labs** and **next_lab**: `next_lab` is the first weak area's
  `retry_lab`, else the first untried lab, else `null` when all 17 pass.
- **summary** and **caveat**.

The **Learn & labs** console tab shows a tracker card with the totals, weak
areas, and a **Retry** button that opens the lab to practice. It refreshes after
every lab run. The timed mock is separate from the tracker and does not count
as a lab.

Progress comes from the local audit log for one tenant and user. It resets if
the local log is cleared and is not synced to Azure. An unknown lab id in an old
event is ignored.

## Setup simulator

`POST /v1/learn/simulate` takes a scenario id and optional `setup` overrides
and returns:

- **findings**: id, severity, area, title, why, fix, exam domain, and doc path.
- **recommended setup**: the setup with every fix applied.
- **alternatives**: one row per change, with the field diff and the modeled
  monthly cost delta for that step.
- **cost**: modeled current and recommended monthly USD, net saving (negative
  means the stronger controls add cost), annual value, a 9-row breakdown, the
  unit assumptions, and a "not verified" note.
- **sales**: a headline, talking points, and a disclaimer. Useful in a customer
  conversation: name the risks, show the better design, and show the modeled
  cost change with assumptions visible.

Scenarios:

| Scenario | What it shows |
| --- | --- |
| `startup-pilot` | Public pilot with 200 EU users on eastus2, no gateway, no limits, LRS, one warm replica. 8 findings (4 high). The stronger controls add modeled cost. |
| `eu-regulated` | Private EU service with gateway, purge job, ZRS, limits, and search. No findings. |
| `over-provisioned` | Small US pilot with GZRS, two warm replicas, and unused search. 3 low findings; modeled net saving $155/month. |
| `zone-and-region` | Service that must survive a zone failure and a region outage, reviewed from a single-region start. 2 high findings; modeled added cost $105/month. |

Rules (13):

| Rule | Severity | Finding |
| --- | --- | --- |
| S01 | high | Public data access is on |
| S02 | high | Identity comes from client headers (no gateway) |
| S03 | high | Region is outside the data-residency area |
| S04 | medium | Retention is not enforced (no purge job) |
| S05 | high | Local storage cannot survive a zone failure |
| S06 | high | No multi-region plan for a region-outage requirement |
| S07 | high | No daily turn limit |
| S08 | medium | No per-user memory item cap |
| S09 | medium | A knowledge requirement has no search |
| S10 | low | AI Search is on with no knowledge need |
| S11 | low | Always-warm replica for a small audience |
| S12 | low | Geo-redundant storage without a recovery requirement |
| S13 | low | Second region without a region-outage requirement |

Overrides are clamped and normalized: unknown keys are ignored, booleans accept
`true/false/1/0/yes/no`, integer fields clamp at zero, region text is cleaned,
and an unknown storage SKU falls back to the scenario value. The same input
gives the same findings and the same modeled cost, except the run id and time.

### Modeled cost assumptions

These are **planning assumptions**, not Azure prices. Replace them with invoice
data before you use a number.

| Assumption | Value (USD/month unless noted) |
| --- | --- |
| Foundry serverless base | 25 |
| Warm Container Apps replica | 35 each |
| Backup storage LRS base | 10 |
| Storage multipliers | ZRS 1.25, GRS 1.6, GZRS 2.0 |
| Azure AI Search (basic) | 75 |
| API Management | 150 |
| Purge job | 5 |
| Private endpoint | 7 each, 4 endpoints = 28 |
| Front Door | 35 |
| Second region | 60 |

The model is intentionally small and deterministic. It does not price tokens,
RUs, egress, or log volume.

## API

| Method and path | Purpose |
| --- | --- |
| `GET /v1/learn` | Catalog: exam facts, tracks, 17 labs, 1 mock summary, 4 scenarios, 13 rules, cost assumptions, caveat. |
| `GET /v1/learn/progress` | Weak-area tracker: totals, per-track counts, areas, weak areas, untried labs, next lab. |
| `POST /v1/learn/labs/{lab_id}/run` | Check a hands-on lab, grade a drill (`{"answer": "zrs"}`), or grade a case study (`{"answers": {"Q1": "managed", ...}}`). |
| `POST /v1/learn/mock/start` | Start the timed mock. Returns the mock id, case story, questions, and timer bounds. |
| `POST /v1/learn/mock/{mock_id}/submit` | Grade the timed mock (`{"answers": {...}}`): checks, score, elapsed time, and timeout flag. |
| `POST /v1/learn/simulate` | Review a setup (`{"scenario": "startup-pilot", "setup": {...}}`). |

The POST routes write audit events (`learn.lab.run`, `learn.mock.start`,
`learn.mock.submit`, `learn.simulation.run`) into the hash chain and add
counters (`learn_labs_run`, `learn_labs_passed`, `learn_mocks_started`,
`learn_mocks_submitted`, `learn_simulations`). Runs and mock sessions are
isolated per tenant and user.

## What is not verified

- No live Azure deployment, policy check, or security scan runs. Findings are
  local design rules from the repo docs.
- Cost is a model from the assumptions above, not an Azure quote.
- Exam facts come from Microsoft Learn in January 2027. Check the official
  pages before you schedule an exam.
- Case-study scores and mock scores are local practice percentages. They are
  not official Microsoft exam scores or pass results.
- The mock timer depends on the local server clock and the browser countdown.
  Sessions live in memory and reset when the API restarts. A late submit is
  flagged, not blocked.
- The tracker reads local audit events only. It does not sync progress to
  Azure, and it does not store a separate progress database. The timed mock is
  not counted in the tracker.
- This project is not affiliated with or endorsed by Microsoft.
