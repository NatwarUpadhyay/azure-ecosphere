# Ecosphere

**Personalized Cloud Harness for Azure AI** — agents remember. Enterprises scale.

Ecosphere is an AI-as-a-Service layer and a copy-and-deploy Azure reference
stack. It gives AI agents governed memory (session, user profile, procedural,
episodic), grounds answers in company knowledge, and ships the enterprise
controls a platform team needs: identity, private networking, audit, evaluation,
and cost visibility.

- **Category:** AI as a Service (AIaaS) / agent platform
- **Platform:** Microsoft Foundry, Foundry Agent Service, Foundry IQ, Copilot, Azure data and governance services
- **Built for:** AZ-305 (Azure Solutions Architect Expert) evidence and a LinkedIn portfolio
- **Status:** Phase 1 walking skeleton: memory API, console, tests, eval gate, Bicep infrastructure

## What works today

| Piece | State |
| --- | --- |
| Memory API (remember, recall, forget, items, consolidate) | Works locally |
| Memory console (`/`) with Session A / Session B demo | Works locally |
| TTL, supersede, secret refusal, audit events, tenant isolation | Tested |
| Eval gate (6 research-based scenarios) | Passes in CI |
| Cosmos DB adapter | Written; needs a live Azure run to verify |
| Bicep infrastructure + `azd` project | Written; needs a live Azure run to verify |
| Knowledge agent definition | Prompt and tool contract done; Foundry wiring is Phase 4 |

## Quick start (local, no Azure needed)

```bash
cd src/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000 and try the demo:

1. **Session A**: type "I prefer short answers and EUR currency." and press Remember.
2. **Session B**: ask "Which currency should I use?" — it recalls the fact with a score.
3. Press **Forget** — the next recall stops using it.
4. Try `password=hunter2` — the API refuses to store it.

Or with curl: see [samples/add-memory-in-10-lines.md](samples/add-memory-in-10-lines.md).

## Tests and eval gate

```bash
cd src/api && pytest -q          # unit and API tests
python evals/run_evals.py        # research-based memory scenarios, exits non-zero on regression
```

## API events

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/healthz` | Service and store status |
| POST | `/v1/memory/remember` | Store a memory item (supersedes same type + key) |
| POST | `/v1/memory/recall` | Ranked recall for a new turn |
| POST | `/v1/memory/forget` | Forget by ids, key, or everything |
| GET | `/v1/memory/items` | List active (or all) items for the user |
| POST | `/v1/memory/consolidate` | Expire stale items and merge duplicates |
| GET | `/` | Memory console |

Identity headers: `X-Ecosphere-Tenant` and `X-Ecosphere-User`. The gateway sets
them in Azure. The API never takes identity from the body.

## Deploy to Azure (Phase 1 stack)

```bash
azd auth login
azd env new ecosphere-dev
azd up
```

Bicep deploys Log Analytics, Application Insights, a managed identity, Key Vault,
Storage, Cosmos DB (serverless), a Foundry account + project + chat model, and
the API on Container Apps. Full behaviour needs a live run; this is not yet
verified against a subscription.

Set `memoryStore=cosmos` (and build the API image first with
`az acr build -f src/api/Dockerfile src/api`, then pass its image as `apiImage`)
to run the API on Cosmos DB.

## Repo layout

```
src/api/app/           memory service, store adapters, HTTP API, console
src/api/tests/         unit and API tests
memory/schema/         JSON Schema for a memory item
memory/policies/       retention, forget, and consolidation policy
evals/                 golden set, thresholds, eval gate runner
agents/                knowledge agent and ops agent definitions
infra/bicep/           Azure infrastructure modules + params
docs/                  architecture, AZ-305 map, memory design, ADRs, launch plan
samples/               add memory to an agent in 10 lines
.github/workflows/     CI: unit tests + eval gate
```

## Documents

| Document | What it covers |
| --- | --- |
| [PLAN.md](PLAN.md) | Product plan: positioning, architecture, Azure map, research, roadmap, launch |
| [docs/architecture.md](docs/architecture.md) | Reference architecture and request flow |
| [docs/az-305-mapping.md](docs/az-305-mapping.md) | Azure design decisions mapped to the four AZ-305 domains |
| [docs/memory-design.md](docs/memory-design.md) | Memory model grounded in 2025-2026 research |
| [docs/linkedin-launch.md](docs/linkedin-launch.md) | Post draft, carousel, demo script |
| [docs/adr/](docs/adr/) | Decision records (Bicep + azd, local-first store) |

## Roadmap

| Phase | Scope | State |
| --- | --- | --- |
| 1 | Memory API, console, tests, eval gate, Bicep, CI | Done (local verified) |
| 2 | Foundry Agent Service memory store adapter, Cosmos role + vector index, Foundry IQ knowledge base | Next |
| 3 | Private endpoints, APIM gateway, policies, multi-env deploy | Planned |
| 4 | Foundry agent wiring, Copilot Studio / Teams channel, optimizer loop | Planned |
| 5 | Multi-region, failover drill, load test, cost numbers | Planned |

## License

MIT. See [LICENSE](LICENSE). Copy the repo into your Azure environment.
