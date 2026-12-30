# Portfolio swarm — 50 agents, 50 features

The portfolio swarm is a deterministic planning and review tool for the six
public repos. It defines **50 agents**. Each agent owns **one feature proposal**
for one repo: 10 for Ecosphere and 8 for each of the five sibling repos.

It is not 50 language-model calls. It reads local files when a checkout folder
is given, makes no network calls, and never claims live Azure proof, measured
cost, or customer use.

Related: [Portfolio architecture](portfolio-architecture.md) · [Portfolio gate](../scripts/check_portfolio.py) · [Ecosphere architecture swarm](architecture-swarm.md)

## Run it

From the Ecosphere repo root:

```bash
python scripts/portfolio_swarm.py --markdown
python scripts/portfolio_swarm.py --json
python scripts/portfolio_swarm.py --repo risk-engine
python scripts/portfolio_swarm.py --focus csv
python scripts/portfolio_swarm.py --repos-dir ../../work/other-repos
python scripts/check_portfolio.py --repos-dir ../../work/other-repos
```

`--repos-dir` is the folder that holds the sibling checkouts. Without it, the
report marks sibling repos as not present and checks only local Ecosphere
evidence.

## How the roster is built

- Each repo has 8 agents (Ecosphere has 10). Every agent has an id (PS01–PS50),
  a name, a role, a discipline, a severity, and one feature id.
- Each feature has an id, repo, title, detail, evidence path, and status
  (`done` or `planned`).
- The gate checks: 50 agents, 50 unique features, one feature per agent, six
  repos, a Mermaid HLD for each repo, and that each `done` feature has its
  evidence file.
- Status is honest. `done` means the code and a check exist in the repo today.
  `planned` means it is only a proposal.

## Feature ledger (50)

### Ecosphere — 10

| ID | Feature | Status | Evidence |
| --- | --- | --- | --- |
| PE01 | Portfolio swarm script with 50 agents | done | `scripts/portfolio_swarm.py` |
| PE02 | Portfolio swarm JSON and Markdown output | done | `scripts/portfolio_swarm.py` |
| PE03 | Portfolio architecture diagrams | done | `docs/portfolio-architecture.md` |
| PE04 | Portfolio swarm document and feature ledger | done | `docs/portfolio-swarm.md` |
| PE05 | Portfolio gate script | done | `scripts/check_portfolio.py` |
| PE06 | Docs check JSON output | done | `scripts/check_docs.py` |
| PE07 | Portfolio gate wired into CI | done | `.github/workflows/ci.yml` |
| PE08 | README and docs index links | done | `docs/README.md` |
| PE09 | Per-repo high-level architecture docs | done | `docs/portfolio-architecture.md` |
| PE10 | Repo and focus filters | done | `scripts/portfolio_swarm.py` |

### Delivery Risk Engine — 8

| ID | Feature | Status | Evidence |
| --- | --- | --- | --- |
| PR01 | Custom factor weights | done | `src/risk_engine/scoring.py` |
| PR02 | Factor reference endpoint | done | `src/risk_engine/api.py` |
| PR03 | CSV assessment export | done | `src/risk_engine/report.py` |
| PR04 | HTML self-contained report | done | `src/risk_engine/report.py` |
| PR05 | Compare two assessments | done | `src/risk_engine/api.py` |
| PR06 | Scenario ranking | done | `src/risk_engine/api.py` |
| PR07 | Sensitivity analysis | done | `src/risk_engine/api.py` |
| PR08 | Batch assessment endpoint | done | `src/risk_engine/api.py` |

### Agentic AI Engineer Framework — 8

| ID | Feature | Status | Evidence |
| --- | --- | --- | --- |
| PN01 | Mermaid architecture diagram from a ZIP | done | `services/architecture_service.py` |
| PN02 | Secret scan with masked findings | done | `services/security_service.py` |
| PN03 | ZIP parser hardening | done | `services/repo_analyzer_service.py` |
| PN04 | Memory dedupe, cap, and delete | done | `services/agentic_service.py` |
| PN05 | PII detection and redaction | done | `services/privacy_service.py` |
| PN06 | OpenRouter retry and shape guard | done | `services/openrouter_service.py` |
| PN07 | Robust planner JSON parser | done | `services/agentic_service.py` |
| PN08 | Repo structure summary | done | `services/repo_analyzer_service.py` |

### Local Repo Explainer — 8

| ID | Feature | Status | Evidence |
| --- | --- | --- | --- |
| PL01 | List jobs with filter and paging | done | `backend/app/api/jobs.py` |
| PL02 | Delete a job | done | `backend/app/api/jobs.py` |
| PL03 | Job result endpoint | done | `backend/app/api/jobs.py` |
| PL04 | Real graph endpoint | done | `backend/app/api/jobs.py` |
| PL05 | Database health check | done | `backend/app/api/health.py` |
| PL06 | Request ID middleware | done | `backend/app/main.py` |
| PL07 | Empty archive and junk guard | done | `backend/app/api/jobs.py` |
| PL08 | Retry a job | done | `backend/app/api/jobs.py` |

### AutoPMO — 8

| ID | Feature | Status | Evidence |
| --- | --- | --- | --- |
| PA01 | Update a project | done | `api/main.py` |
| PA02 | WBS Markdown export | done | `api/report.py` |
| PA03 | Risk register Markdown export | done | `api/report.py` |
| PA04 | Deterministic task owners | done | `api/engine.py` |
| PA05 | Phase dates from a start date | done | `api/engine.py` |
| PA06 | Critical path summary | done | `api/engine.py` |
| PA07 | Portfolio summary endpoint | done | `api/main.py` |
| PA08 | WBS CSV export | done | `api/report.py` |

### Agentic Infrastructure Blueprint — 8

| ID | Feature | Status | Evidence |
| --- | --- | --- | --- |
| PB01 | Risk label and stricter policy | done | `agent/policy.py` |
| PB02 | Batch policy classification | done | `agent/policy.py` |
| PB03 | Single-use approval queue | done | `agent/approvals.py` |
| PB04 | Append-only JSONL audit log | done | `agent/audit_log.py` |
| PB05 | Safe LLM command parser | done | `agent/plan.py` |
| PB06 | Policy CLI | done | `agent/policy_cli.py` |
| PB07 | Markdown decision report | done | `agent/report.py` |
| PB08 | Agent tests in CI | done | `agent/test_portfolio_features.py` |

## Status after this run (local checks)

All 50 features are marked `done`. Each repo was checked locally with its own
test command and linter:

| Repo | Local check | Result |
| --- | --- | --- |
| Ecosphere | `check_portfolio.py --repos-dir`, `check_docs.py`, release gate | 50/50 features, 48 diagrams, 310 links, gate ok |
| Delivery Risk Engine | `pytest -q`, `ruff check src tests` | 39 passed, ruff clean |
| Agentic AI Engineer Framework | `pytest tests -q`, `ruff check tests` | 27 passed, ruff clean on new files |
| Local Repo Explainer | `pytest backend/tests -q`, `ruff check` | 24 passed, ruff clean |
| AutoPMO | `pytest -q`, `ruff check api tests` | 25 passed, ruff clean |
| Agentic Infrastructure Blueprint | `pytest test_policy.py test_portfolio_features.py -q`, `ruff check` | 30 passed, ruff clean |

## Status notes

- Local checks only. Each repo check is listed in its own README or docs.
- No live cloud behavior is claimed by this ledger: no Azure deploy, no live
  OpenRouter call in CI, no live model call, no paying customers.
- Weights, agent names, and counts are fixed. Changing the roster means
  updating this document, `scripts/portfolio_swarm.py`, and the gate together.
