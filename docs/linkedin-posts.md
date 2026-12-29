# LinkedIn posts and keyword bank (v1.2.0)

Use these drafts to post about the release. Every claim below is checked in
this repository: 316 tests, 99% branch coverage, eval gates 6/6 and 12/12,
12 Bicep modules compile with 0 errors. A live Azure deployment is **not**
verified yet. Do not add claims that are not in the repo.

## Post 1 — Forward Deployed Engineer angle

> Most AI demos show a prompt. Production agents need a **harness**.
>
> I built Ecosphere (open source, MIT): a reference stack for governed agent
> memory on Azure. Here is what that means in practice:
>
> 1. **Agent harness and loop** — every message runs one bounded loop:
>    receive → extract → remember → recall → knowledge → answer, with a step
>    trace you can inspect.
> 2. **Context engineering** — a context packet shows exactly what enters the
>    model window: instructions, recalled memory, knowledge passages, user
>    message. Token budget bar, dropped items with reasons, deterministic
>    context hash. No hidden prompt stuffing.
> 3. **Memory lifecycle** — typed memory (profile, procedure, episode,
>    session), supersede on the same key, TTL expiry, selective forgetting,
>    consolidation, export.
> 4. **MCP tools** — one endpoint, eight tools, schemas, read-only
>    annotations, useful errors.
> 5. **Guardrails** — secret refusal, prompt-injection refusal, tenant and
>    user isolation, quotas, human-in-the-loop.
> 6. **Human-in-the-loop with separation of duties** — the intent-to-cloud
>    planner turns a plain-English requirement into a deployment plan
>    (compute, LRS/ZRS/GZRS storage, region, policies, Bicep parameters). It
>    never deploys. A second user must approve the plan hash.
> 7. **Observability and audit** — a SHA-256 hash-chained audit trail detects
>    edits and removals; `GET /v1/memory/audit/verify` reports the first bad
>    index.
> 8. **Evals and evals gates** — a 12-scenario planner golden set and a
>    6-scenario memory golden set run in CI on every push.
>
> Proof you can run: 316 tests, 99% branch coverage, eval gates 6/6 and 12/12,
> 12 Bicep modules compile with 0 errors, bundle-size budget in CI.
>
> Not verified yet, and I say so in the repo: live `azd up`, live Foundry
> models, Cosmos vector search, failover, and cost per 1,000 turns.
>
> Code + docs: https://github.com/NatwarUpadhyay/azure-ecosphere
>
> #AgenticAI #ContextEngineering #MCP #ForwardDeployedEngineer #Azure #Evals

## Post 2 — AI Product Manager angle

> What I learned building an agentic AI product: the model is not the product.
> The harness is.
>
> Agent reliability comes from five product decisions:
>
> - **Plan, approve, execute.** The intent-to-cloud planner drafts a plan from
>   plain English: compute (Foundry serverless, GPU, Azure ML), storage
>   redundancy (LRS, ZRS, GRS, GZRS), region, policies, Bicep parameters. It
>   refuses secrets and injection phrases. It never deploys. A second user
>   approves the plan hash. That is human-in-the-loop by design.
> - **Deterministic first.** The planner and the default answers are rules, not
>   model calls. Same input → same plan hash, same context hash. A model seam
>   is optional and falls back cleanly.
> - **Context engineering is a product surface.** Users can see the context
>   budget, the recalled memory, and the dropped items. Trust comes from
>   visible curation, not a longer prompt.
> - **Evals are the spec.** A golden set per feature (12 planner scenarios, 6
>   memory scenarios) runs in CI. A regression fails the build.
> - **Guardrails and audit are features.** Secret refusal, injection refusal,
>   tenant isolation, quotas, a hash-chained audit trail, and an honest
>   "not verified yet" list for cloud gates.
>
> If you are hiring AI PMs or Forward Deployed Engineers who can ship agentic
> systems with evals, guardrails, and customer-ready docs: this repo is my
> work sample. Open source, MIT.
>
> https://github.com/NatwarUpadhyay/azure-ecosphere
>
> #AIPM #AgenticAI #ContextEngineering #Evals #Guardrails #HumanInTheLoop #Azure

## Post 3 — Short post: the context packet

> Prompt engineering words the instruction. **Context engineering** decides
> what enters the window.
>
> New in Ecosphere: a context packet preview. For one message you see:
>
> - instructions (always in)
> - recalled memory, best score first
> - knowledge passages, when search is configured
> - the user message
>
> …counted against a token budget, with dropped items and reasons listed, a
> deterministic SHA-256 hash, no model call, no memory write, and an audit
> event.
>
> A harness that shows its context is easier to trust, test, and debug.
>
> Open source: https://github.com/NatwarUpadhyay/azure-ecosphere
>
> #ContextEngineering #AgenticAI #AgentHarness #Azure

## ATS keyword bank (AI PM and FDE roles)

LinkedIn posts are not parsed by an ATS. Recruiters and sourcing tools search
text, so use the words that describe real work you can defend in an interview.
Every keyword below maps to something in this repository.

| Keyword | Where it is real in the repo |
| --- | --- |
| Agentic AI, AI agents | `src/api/app/harness.py`, `docs/agent-harness.md` |
| Agent harness, scaffold, loop engineering | six-step turn loop with trace, step and error policy in `docs/agent-harness.md` |
| Context engineering, context window, token budget | `src/api/app/context_packet.py`, `docs/context-engineering.md`, Context tab |
| Memory, long-term memory, memory lifecycle | `src/api/app/service.py`, `docs/memory-design.md` |
| RAG, retrieval-augmented generation, embeddings, vector search | `src/api/app/embeddings.py`, `knowledge.py`, Cosmos vector policy |
| MCP (Model Context Protocol), tool calling, tool schemas | `src/api/app/mcp.py`, `docs/mcp.md` |
| Evals, evaluation harness, golden set, regression gate | `evals/`, `src/api/app/evals.py`, CI |
| Guardrails, input validation, prompt injection, secret refusal | `looks_sensitive`, `planner.py`, `SECURITY.md` |
| Human-in-the-loop, approval gate, separation of duties | `POST /v1/cloud/plan/approve`, ADR 0007 |
| Observability, tracing, audit trail, tamper-evident | turn trace, hash-chained audit, ADR 0008 |
| AI governance, compliance, data residency, GDPR, HIPAA, SOC 2 | retention policy, planner compliance rules, `docs/adoption-guide.md` |
| Infrastructure as Code, Bicep, Azure Landing Zone, AZ-305 | `infra/bicep/`, `docs/az-305-mapping.md` |
| Intent-to-cloud, natural language to infrastructure, deployment planning | `src/api/app/planner.py`, `docs/cloud-planner.md` |
| Forward Deployed Engineer, customer discovery, integration, handover | `docs/adoption-guide.md`, `docs/release-checklist.md`, `docs/deployment.md` |
| Cost model, FinOps, unit economics | `docs/cost-model.md` (drivers and formula, no invented prices) |
| ROI, dollars saved per client per month, payback period, 12-month ROI, TCO, cost per 1,000 turns, cost per resolved ticket, deflection rate | `docs/roi-model.md`, `scripts/roi_calculator.py` (illustrative inputs, not a quote) |
| Vision, north-star metric, roadmap, feature catalog, founder brief | `docs/vision-and-goals.md`, `docs/features.md`, `docs/roadmap.md`, `docs/founder-brief.md` |
| Agent Skills, AGENTS.md, llms.txt, Claude Code skill, MCP server config, one-command demo, fork-worthy | `AGENTS.md`, `llms.txt`, `skills/`, `integrations/mcp/`, `compose.yaml`, `Makefile`, `docs/growth-playbook.md` |
| AI product management, PRD, roadmap, pilot, success metrics | `docs/architecture-roadmap.md`, `docs/linkedin-launch.md` |
| Zero secrets, managed identity, least privilege | `infra/bicep/`, `SECURITY.md` |

Add one ROI line only with its inputs: "The repo ships an ROI calculator: you put in your own rates, and it returns dollars saved per client per month, payback, and cost per 1,000 turns. No vendor prices."

Add one line for the agent era: "It is agent-ready: AGENTS.md, llms.txt, two Agent Skills, ready MCP configs for Claude Desktop, Cursor, and VS Code, and `docker compose up`."

Words to avoid unless you can prove them: "production-ready on Azure",
"handles any scale", "zero hallucinations", "fully autonomous", "blockchain".
The repo says what is verified, and so should the post.
