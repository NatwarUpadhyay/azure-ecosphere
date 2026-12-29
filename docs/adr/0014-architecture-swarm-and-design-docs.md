# ADR 0014 — Architecture swarm and the design-doc pack

- **Status:** Accepted
- **Date:** 2026-12-29
- **Release:** v1.9.0
- **Related:** [architecture-swarm.md](../architecture-swarm.md), [hld.md](../architecture/hld.md), [lld.md](../architecture/lld.md), [agent-concepts.md](../architecture/agent-concepts.md), ADR 0012 (VC swarm)

## Context

v1.8.0 had one short architecture page, a context diagram, and a table of
deployment units. It had no container or component view, no low-level
sequence for recall, context, orchestration, checkpoints, audit, MCP, or plan
approval, and no single page that separated shipped agent features from
concepts the product does not implement (ReAct tool loops, A2A, Entra Agent
ID, OTel GenAI export, LLM-as-judge evals).

The VC swarm proved a useful pattern: a fixed roster of reviewer personas
that reads live product state, gives one specific finding each, and ranks
demands. Architecture review had no such mechanism, so architectural gaps
were listed in prose and could drift from the code.

## Decision

1. **Add an architecture review swarm of 60 agents** in
   `src/api/app/arch_swarm.py`:
   - 60 reviewers `AR01`–`AR60` across 12 disciplines, 5 each: HLD/C4, LLD,
     agentic AI, memory/data, context/retrieval, evals, security/identity,
     protocols, reliability, observability/FinOps, Azure/enterprise, and
     developer experience/docs.
   - Each reviewer has a role, severity, conviction, one finding tied to the
     current build, and exactly two demands from a catalog of 30 architecture
     demands `A01`–`A30`.
   - Ranking is the same deterministic formula as the VC swarm: severity
     weight (3/2/1) × conviction, × 1.5 when a focus token matches. Ties sort
     by demand count, then id.
   - API: `GET /v1/arch/swarm` and `POST /v1/arch/review`. The review writes
     one `arch.swarm.run` audit event, increments `arch_swarm_runs` and
     `arch_agent_reviews`, and isolates state per tenant and user.
2. **Make the demand status honest.** 20 demands are `shipped` in v1.9.0 and
   point to files added in this release. 10 are `proposed` and map to existing
   roadmap/architecture-next items or explicit concept gaps. Nothing is
   marked shipped unless the file exists and tests or docs checks cover it.
3. **Add the design-doc pack**:
   - `docs/architecture/hld.md`: context, container, and component diagrams,
     run lifecycle, team-run sequence, deployment and trust boundaries, data
     flow, approval sequence, quality attributes.
   - `docs/architecture/lld.md`: module dependencies, API map, ER model, turn
     and recall flows, context assembly, orchestration, checkpoint resume,
     audit chain, MCP path, approval state machine, eval gate, swarm flow,
     error map, known gaps.
   - `docs/architecture/agent-concepts.md`: shipped/partial/proposed/not-here
     map for the agent harness, ReAct, tool loops, MCP, sub-agents, memory
     types, context engineering, RAG, evals, LLM-as-judge, guardrails, HITL,
     observability, OTel GenAI, durable execution, checkpoints, A2A, Entra
     Agent ID, agent identity, and registry.
4. **Add an eighth console tab, Architecture** (`ArchPanel.jsx`), with a
   focus input, run button, verdict, ranked demand list with shipped/proposed
   pills and doc paths, and 60 agent cards. It keeps state on tab switch.
5. **Wire the gate**: backend tests for the swarm and docs wiring, a Vitest
   test file for the panel, an updated app-tab test, and release docs/feature
   rows. CI continues to run backend tests, frontend tests, evals, docs check,
   and the bundle budget.

## Consequences

- A reviewer can run one call and get a ranked, reproducible architecture
  review, instead of reading six documents.
- The demand catalog creates a visible backlog. Proposed demands must not be
  described as shipped; tests assert that shipped rows name existing files and
  that the status split stays 20/10.
- The console gains an eighth tab and about 2 kB gzip of JS, still inside the
  110 kB budget.
- The swarm is not a model and not an independent audit. It cannot find a
  design flaw the roster does not name. Adding a new architecture concern
  means adding a reviewer and a demand, then updating tests.
- **Not verified:** live Azure deployment, failover, cost per 1,000 turns,
  A2A or Entra Agent ID behavior, OTel export, eval quality of a live model,
  and customer use. MCP and A2A dates in the concepts page describe public
  announcements; the repo does not test external protocol compliance.
