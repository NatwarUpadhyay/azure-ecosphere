# Ecosphere documentation

Start with the README at the repository root. This page lists every document in
this folder and who it is for.

## Start here

| Document | What it covers |
| --- | --- |
| [Vision and goals](vision-and-goals.md) | Vision, mission, six pillars, principles, 12-month goals, north-star metric. |
| [Feature catalog](features.md) | Every shipped feature (F1–F113) with pillar, proof, status, and ROI lever. |
| [Learning labs and setup simulator](learning-labs.md) | Seventeen labs (hands-on, design drills including five AZ-104 prerequisite labs, and two AZ-305 case studies), a timed 15-minute mock with six questions and a score, weak-area tracker, exam facts, setup scenarios, findings, alternatives, modeled cost, and sales summary. |
| [Medium post draft: AZ-304 and the AZ-305 path](medium-az-304-guide.md) | Ready-to-edit Medium post: prerequisites, six-week plan, free labs, and sales simulator. |
| [Portfolio architecture](portfolio-architecture.md) | One high-level Mermaid diagram for each of the six public repos, plus the portfolio map. |
| [Portfolio swarm](portfolio-swarm.md) | 50 agents, 50 feature proposals across six repos, status ledger, and the gate script. |
| [Multi-agent team](multi-agent.md) | The six-agent orchestrator: roles, handoff protocol, routes, hop budget, API, console tab, model synthesizer, parallel fan-out, checkpoints, helper depth, and tool allow-lists. |
| [Pitch, customers, and pricing](pitch-and-pricing.md) | Pitch narrative, four buyer segments, proposed 2026 pricing, price tests, agent-loop vocabulary, fork guide, and ATS keywords. |
| [Architecture swarm](architecture-swarm.md) | 60 architecture reviewer agents, 30 demands A01–A30 (25 shipped, 5 proposed), ranking, API, and the Architecture console tab. |
| [Agent interoperability and operations](agent-interop-and-ops.md) | SSE trace, idempotency keys, signed webhooks, agent identities, A2A-shaped endpoint, and OTLP GenAI export, with limits and non-claims. |
| [VC swarm](vc-swarm.md) | 50 VC critic personas, weighted demand ranking, focus boost, API, audit event, and the VC swarm console tab. |
| [Founder features](founder-features.md) | The 50 runnable features demanded by the critics (V01–V50, catalog F51–F100). |
| [High-level design](architecture/hld.md) | C4 context, container, and component views; run lifecycle; deployment and trust boundaries; data flow; quality attributes. |
| [Low-level design](architecture/lld.md) | ER model, module dependencies, turn, recall, context, orchestration, checkpoints, audit, MCP, approvals, evals, and swarm flows. |
| [Modern agent concepts](architecture/agent-concepts.md) | Shipped, partial, proposed, and not-here status for harness, ReAct, MCP, A2A, memory, context, RAG, evals, guardrails, HITL, observability, Entra Agent ID, and more. |
| [Next 60 architecture changes](architecture-next.md) | The multi-agent-first expansion of the roadmap with size and exit gate for each item. |
| [ADR 0010](adr/0010-multi-agent-orchestrator.md) | Why a bounded deterministic orchestrator with explicit handoffs. |
| [ADR 0011](adr/0011-agent-runtime-hardening.md) | Model synthesizer, parallel workers, hop checkpoints, helper depth, and tool allow-lists. |
| [Roadmap](roadmap.md) | Every upcoming feature (R1–R22) with status, exit gate, and ROI lever; not-planned list. |
| [ROI model](roi-model.md) | Dollars saved per client per month: levers, formulas, illustrative scenarios, 30-day pilot plan. |
| [Founder brief](founder-brief.md) | Problem, why now, proof, honest gap, buyers, business model, 90-day plan, ask. |
| [Release checklist](release-checklist.md) | The go/no-go list: open-source gates (verified) and cloud gates (yours to run). |
| [Adoption guide](adoption-guide.md) | Three paths: founder, product team, enterprise platform team. |
| [Architecture](architecture.md) | Short reference view plus the design-doc map to HLD, LLD, concepts, ADR 0014, and ADR 0015. |
| [Architecture roadmap](architecture-roadmap.md) | High-level and low-level design in six phases with exit gates. |

## Design

| Document | What it covers |
| --- | --- |
| [Memory design](memory-design.md) | Memory types, TTL, supersede, consolidation, forget, and the research behind them. |
| [ADR folder](adr/) | Fifteen architecture decision records (Bicep + azd, local-first store, rule-based extractor, model answer seam, quotas, MCP, intent-to-cloud planner, hash-chained audit, context packet preview, multi-agent orchestrator, hardened agent runtime, VC swarm and founder features, frontend tests and pitch surface, architecture swarm and design docs, agent interoperability and operations). |
| [MCP guide](mcp.md) | The eight MCP tools and how to call them from MCP clients. |
| [Cloud planner](cloud-planner.md) | Plain-English requirement to a deployment plan: rules, catalog, approval, limits. |
| [Cost model](cost-model.md) | Cost drivers, the formula, and how to measure cost per 1,000 turns. |
| [Context engineering](context-engineering.md) | The context packet: what enters the model window, budget, drops, hash, limits. |
| [Agent harness](agent-harness.md) | Harness, loop, guardrails, tools, evals and observability mapped to the code. |
| [LinkedIn posts](linkedin-posts.md) | Three post drafts and an ATS keyword bank for AI PM and FDE roles. |
| [Learning labs](learning-labs.md) | Hands-on labs, design drills, setup simulator rules, cost assumptions, and API. |
| [Foundry agent wiring](foundry-agent.md) | How an agent calls the API or the MCP endpoint. |

## Operations and security

| Document | What it covers |
| --- | --- |
| [Enterprise baseline](enterprise-baseline.md) | Controls table, production settings, purge job, and go-live checklist. |
| [Network guide](network.md) | Private endpoints, private DNS, and the private network profile. |
| [Continuity runbook](continuity.md) | Backup, restore, and failover steps with targets. |
| [AZ-305 mapping](az-305-mapping.md) | How the stack maps to the Azure Solutions Architect domains. |

## Launch and community

| Document | What it covers |
| --- | --- |
| [LinkedIn launch plan](linkedin-launch.md) | Assets, post draft, and demo script for v1.0.0. |
| [Growth playbook](growth-playbook.md) | What made viral AI repos spread, the keyword map, and a 30-day launch plan. |
| [Agent entry points](../AGENTS.md) | `AGENTS.md`, `CLAUDE.md`, `llms.txt`, two Agent Skills, MCP configs, `compose.yaml`, `Makefile`. |
| [Contributing](../CONTRIBUTING.md) | How to set up, test, and open a pull request. |
| [Security policy](../SECURITY.md) | How to report a vulnerability and the operator responsibilities. |

## Checking the docs

```bash
python scripts/check_docs.py
```

The check verifies that every Mermaid fence is well formed, that every local
link resolves, and that the SVG assets parse. CI runs it on every push.
