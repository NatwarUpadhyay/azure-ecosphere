<div align="center">

<img src="docs/assets/hero-animated.svg" alt="Ecosphere — an animated glowing sphere of connected memory nodes with orbiting light rings above a dark azure background" width="100%" />

# 🌍 Ecosphere

### Governed memory for Azure AI agents on Microsoft Foundry

**Agents remember. Enterprises scale.**

[![License: MIT](https://img.shields.io/badge/License-MIT-2dd4bf.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB.svg?logo=python&logoColor=white)](src/api)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688.svg?logo=fastapi&logoColor=white)](src/api/app/main.py)
[![Azure](https://img.shields.io/badge/Azure-Foundry%20%2B%20Cosmos%20DB-0078D4.svg?logo=microsoftazure&logoColor=white)](infra/bicep)
[![Tests](https://img.shields.io/badge/tests-421%20passing-34d399.svg)](.github/workflows/ci.yml)
[![Eval gate](https://img.shields.io/badge/eval%20gate-18%2F18%20passing-34d399.svg)](evals/golden-set.jsonl)
[![Release](https://img.shields.io/badge/release-v2.0.0-34d399.svg)](https://github.com/NatwarUpadhyay/azure-ecosphere/releases/tag/v2.0.0)
[![Template](https://img.shields.io/badge/GitHub-use%20as%20template-a78bfa.svg?logo=github)](https://github.com/NatwarUpadhyay/azure-ecosphere/generate)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-a78bfa.svg)](#-contributing-and-forking)
[![MCP](https://img.shields.io/badge/MCP-8%20tools-4c9aff.svg)](docs/mcp.md)
[![Agent Skills](https://img.shields.io/badge/agent%20skills-2%20ready-a78bfa.svg)](skills/)
[![AGENTS.md](https://img.shields.io/badge/AGENTS.md-ready-34d399.svg)](AGENTS.md)
[![llms.txt](https://img.shields.io/badge/llms.txt-for%20LLMs-2dd4bf.svg)](llms.txt)
[![Docker](https://img.shields.io/badge/docker%20compose-one%20command-2496ED.svg)](compose.yaml)

</div>

> **TL;DR** — Ecosphere is an open-source, **governed memory layer for Microsoft Foundry agents on Azure**. Your agents remember users across sessions, ground answers in company knowledge, and run inside enterprise controls: identity, private network, audit, evaluation, and cost limits. Try the full memory demo locally in 2 minutes with **zero Azure cost** — open the console, press **Run full demo**, and watch the agent remember, recall in a new session, supersede a stale value, forget, and refuse a secret. Then deploy the same stack into your own tenant with `azd up`.
>
> **Status: v2.0.0 reference release, verified locally.** 373 backend tests, 73 frontend tests, 97% branch coverage, memory eval gate 6/6, planner eval gate 12/12, Bicep compiles with 0 errors, the bundle stays in its size budget, and the console is checked in a browser. A live `azd up`, live Foundry models, Cosmos vector search, failover, cost, live Entra Agent ID, external A2A conformance, real webhook receivers, and a live OTel collector are **not verified yet** — the cloud gates are listed in [docs/release-checklist.md](docs/release-checklist.md).

**New here? Three steps.**

1. **See it work:** scroll the product page in the [README preview](#-see-the-console), or run the quickstart and open the console.
2. **Check the claims:** every number links to a check you can run in [Tests and eval gate](#-tests-and-eval-gate). The 5-minute review path is in [Evaluate this repo in 5 minutes](#-evaluate-this-repo-in-5-minutes).
3. **Go deeper:** the [docs index](docs/README.md) lists every guide, and [CONTRIBUTING.md](CONTRIBUTING.md) explains how to send a fix. Pilot feedback and design partners are welcome: open an issue with your use case.

> **Using an AI coding agent (Claude Code, Codex, Cursor, Copilot, OpenClaw)?** Point it at this repo's [`llms.txt`](llms.txt) and [`AGENTS.md`](AGENTS.md), or paste the prompt in [For AI agents](#-for-ai-agents-and-the-humans-who-ask-them). Two Agent Skills, ready MCP configs, and a one-command local demo are included.

---

## 📖 Table of Contents

- [🌟 What is Ecosphere?](#-what-is-ecosphere)
- [🎯 Who should fork or use Ecosphere?](#-who-should-fork-or-use-ecosphere)
- [💎 The value for the user, the team, and the company](#-the-value-for-the-user-the-team-and-the-company)
- [🧭 Adoption guide — three ways to use Ecosphere](#-adoption-guide--three-ways-to-use-ecosphere)
- [😤 The problem it solves](#-the-problem-it-solves)
- [🧠 What you get](#-what-you-get)
- [🧭 Architecture and flow diagram](#-architecture-and-flow-diagram)
- [🗺 Architecture roadmap — HLD and LLD in six phases](#-architecture-roadmap--hld-and-lld-in-six-phases)
- [🖥 See the console](#-see-the-console)
- [☁️ Cloud planner — plain English to a deployment plan](#️-cloud-planner--plain-english-to-a-deployment-plan)
- [🧭 Context engineering — what enters the model window](#-context-engineering--what-enters-the-model-window)
- [💼 For founders and enterprise buyers — ROI, roadmap, and the business case](#-for-founders-and-enterprise-buyers--roi-roadmap-and-the-business-case)
- [🤖 For AI agents (and the humans who ask them)](#-for-ai-agents-and-the-humans-who-ask-them)
- [🚀 Quick start (2 minutes, no Azure needed)](#-quick-start-2-minutes-no-azure-needed)
- [🧾 Evaluate this repo in 5 minutes](#-evaluate-this-repo-in-5-minutes)
- [🧪 Tests and eval gate](#-tests-and-eval-gate)
- [☁ Deploy to Azure](#-deploy-to-azure)
- [🔌 API reference](#-api-reference)
- [🧬 How memory works](#-how-memory-works)
- [🛡 AZ-305 mapping](#-az-305-mapping)
- [📁 Repository map](#-repository-map)
- [🗓 Project status and roadmap](#-project-status-and-roadmap)
- [❓ FAQ](#-faq)
- [🤝 Contributing and forking](#-contributing-and-forking)
- [🧰 Tech stack and keywords](#-tech-stack-and-keywords)
- [📚 Research and references](#-research-and-references)
- [📄 License](#-license)

---

## 🌟 What is Ecosphere?

**Ecosphere is a production-shaped harness that turns a stateless Azure AI agent into one that remembers, and gives your platform team every control it needs to run that agent at company scale.**

It combines two things in one repo:

1. **A memory service** — a small HTTP API (`src/api`) with four memory types (session, profile, episode, procedure), a full lifecycle (remember → supersede → recall → forget → consolidate), TTL, secret refusal, tenant isolation, and an audit trail.
2. **An Azure reference stack** — Bicep modules and an `azd` project (`infra/bicep`, `azure.yaml`) that deploy the API, Azure Cosmos DB, Microsoft Foundry (account, project, chat model), Key Vault, Storage, Log Analytics, Application Insights, managed identity, and RBAC into **your own tenant**.

It sits beside **Microsoft Foundry Agent Service, Foundry IQ, Azure OpenAI, and Microsoft Copilot Studio** — it does not replace them. It is the **memory + harness layer** that companies copy instead of building the same glue in every project.

**In one sentence:** *RAG is how your agent knows the company. Ecosphere is how your agent knows the user — safely, cheaply, and in your Azure tenant.*

**How is this different?**

| Approach | Remembers the user across sessions | Replaces stale facts | Refuses secrets and audits reads | Runs in your own tenant |
| --- | --- | --- | --- | --- |
| Chat history + a long prompt | Only inside one thread; you resend it every time | No | No | n/a |
| RAG over documents | No — it knows the company, not the user | No | Depends on the pipeline | Usually |
| A custom table bolted onto the agent | Yes, if you build the lifecycle | Only if you build it | Only if you build it | Yes |
| **Ecosphere** | **Yes, from a user id and the question** | **Yes: key-slot supersede, TTL, and an eval gate that fails on stale reuse** | **Yes: 422 on secret-like text, audit on every action** | **Yes: Bicep + `azd`, managed identity, no keys** |

Ecosphere is a reference stack, not a hosted service. It sits beside Microsoft Foundry Agent Service, Foundry IQ, Azure OpenAI, and Microsoft Copilot Studio, and it does not replace them.

---

## 🎯 Who should fork or use Ecosphere?

| You are… | Use Ecosphere to… |
| --- | --- |
| 🚀 **A founder or CTO** building an AI product on Azure | Ship a personalized agent in days, not months. Get memory, guardrails, audit, and cost control before your first enterprise customer asks for them. |
| 🛠 **A platform engineer** running an AI platform team | Stop rebuilding identity, tracing, evaluation, and gateway glue per project. Give every team the same memory API and deploy pattern. |
| 🏛 **An Azure solution architect** designing enterprise AI | Use the Bicep modules, ADRs, and diagrams as a starting reference. Every design choice maps to AZ-305 domains. |
| 🤖 **An AI / ML engineer** building agents with Microsoft Foundry | Add durable memory and procedural knowledge to Foundry Agent Service agents without standing up a new memory database. |
| 🎓 **An AZ-305 candidate** (Azure Solutions Architect Expert) | Study a real, runnable stack that touches identity, governance, monitoring, data, business continuity, and infrastructure in one project. |
| 🏢 **A consultancy or systems integrator** | Reuse the harness as a delivery accelerator for clients who must keep data in their own Azure subscription. |
| 🧑‍💻 **An open-source contributor** | Improve memory design, evaluation, Copilot integration, or Azure modules. Issues and pull requests are welcome. |

**Fork or click "Use this template" if this is you:**

- ✅ You are building **AI agents on Azure** and your users complain the agent "forgets" them.
- ✅ You need **enterprise AI controls** — Entra ID, private networking, audit, policy, budgets — from day one.
- ✅ You want a **memory layer for Microsoft Foundry** that runs inside your own tenant, not a black-box SaaS.
- ✅ You want **evaluation in CI**, not vibes, so memory regressions are caught before deploy.
- ✅ You are preparing for **AZ-305** or an Azure architecture interview and want concrete design decisions to talk about.

**Not the right fit if:** you need a fully managed, multi-region production service today. This is a **reference harness**: the memory core is tested, the Azure stack compiles, and the hardening code is in the repo. A live Azure deployment and the tenant portal steps are still yours to verify (tracked below).

---

## 💎 The value for the user, the team, and the company

**From the user's side: before and after**

| Without Ecosphere | With Ecosphere |
| --- | --- |
| A user must repeat preferences, context, and past decisions in every new chat. | The agent recalls the user's profile, preferences, procedures, and past outcomes in a new session. It needs only the user id and the question. No chat history. |
| A wrong or old value lives on and gets reused. | A new value for the same key replaces the old one. Expired items leave recall. The eval gate fails on stale-memory reuse. |
| A pasted password or API key may land in a database. | Secret-like text is refused with `422` and audited. Nothing is stored. |
| "Delete my data" takes a ticket and a script. | Forget one item, one key, or everything. Export all items and audit events for one user. Hard-purge inactive items after the retention window. |
| Nobody can say who read or changed what. | Every memory read, write, refusal, delete, export, and purge writes an audit event. |
| Each team builds its own identity, limits, tracing, and tests. | One stack and one deploy pattern: managed identity, Key Vault, private endpoints, audit, limits, metrics, and an eval gate in CI. |
| AI cost is unknown until the invoice. | TTL by memory type, consolidation, scale-to-zero, serverless Cosmos DB, per-tenant turn limits, an item cap per user, and a usage view. |

**Who gets what — and the proof you can check now**

| Who | What they get | Proof in this repo |
| --- | --- | --- |
| 👤 **The end user** | An assistant that remembers them across sessions and answers with their own context. | Quick start demo: recall in a new session, supersede, forget, secret refusal. |
| 🛠 **The product team** | Memory in an agent through plain HTTP, an MCP endpoint, or starter clients in Python and TypeScript. | 48 API routes, 8 MCP tools, [`samples/agent_client.py`](samples/agent_client.py), [`samples/typescript/ecosphere.ts`](samples/typescript/ecosphere.ts), [docs/adoption-guide.md](docs/adoption-guide.md). |
| 🛡 **Security and compliance** | Tenant and user isolation, secret refusal, TTL, export, forget, audit, signed webhooks, idempotent retries, private network, policy baseline. | 373 backend + 73 frontend tests pass, including isolation, refusal, client fallback, idempotency, webhook signing, agent token, and release-gate cases; controls table in [docs/adoption-guide.md](docs/adoption-guide.md). |
| 💰 **Finance and FinOps** | Turn limits, item caps, usage counters, Prometheus metrics, and cost-aware defaults. | `GET /v1/usage`, `GET /metrics`, `ECOSPHERE_DAILY_TURN_LIMIT`, `ECOSPHERE_MAX_ITEMS_PER_USER`. |
| 🏗 **The platform or architecture team** | A reference stack they can fork instead of rebuilding glue in every project. | 12 Bicep modules compile with 0 errors; 15 decision records in [`docs/adr/`](docs/adr/); AZ-305 mapping. |
| 🎓 **A learner or AZ-305 candidate** | A small, runnable system that covers identity, data, governance, continuity, and infrastructure in one place. | Local mode runs with no Azure account and no cost. |

**Checked on the last run:** 373 backend + 73 frontend tests pass, 97% branch coverage · memory eval gate 6/6 (recall accuracy 1.00, stale-memory violations 0) · planner eval gate 12/12 · Bicep compiles with 0 errors · 48 API routes · 8 MCP tools · 15 decision records.

---

## 🧭 Adoption guide — three ways to use Ecosphere

| You are… | Start with | What you get |
| --- | --- | --- |
| 🚀 **Founder or solo developer** | [Path A in docs/adoption-guide.md](docs/adoption-guide.md#-path-a--founder-or-solo-developer) | Memory in your agent in 15 minutes. Use `POST /v1/memory/turn`, or copy [`samples/agent_client.py`](samples/agent_client.py) (Python) / [`samples/typescript/ecosphere.ts`](samples/typescript/ecosphere.ts) (Node, Next.js). |
| 🛠 **Product team with its own agent** | [Path B in docs/adoption-guide.md](docs/adoption-guide.md#-path-b--product-team-with-its-own-agent) | Two patterns (harness turn, or recall/remember/forget as agent tools), prompt-safety rules, and an eval scenario for your own CI. |
| 🏢 **Enterprise platform team** | [Path C in docs/adoption-guide.md](docs/adoption-guide.md#-path-c--enterprise-platform-team) | A controls table, production settings, and a go-live checklist: tenant isolation, secret refusal, TTL, export, forget, audit, cost guards, usage view, metrics, private network, eval gate. |

---

## 😤 The problem it solves

| Pain | What Ecosphere does |
| --- | --- |
| 😵 **Agents have amnesia.** Every new session starts from zero, and users repeat themselves. | User **profile memory** is recalled automatically in a brand-new thread — with no chat history. |
| 🧟 **Chat history is not memory.** A session transcript does not extract durable facts, preferences, or how-to procedures. | **Extraction-free contract:** the agent writes facts, procedures, and episodes through a simple API with TTL and key slots. |
| 🗑 **Memory goes stale and wrong.** Old values live forever and get reused. | A new value for the same key **supersedes** the old one. Expired items leave recall. The eval gate fails on stale-memory reuse. |
| 🔓 **Memory is a privacy risk.** Secrets get pasted into chats; users cannot delete data. | **Secret-like content is refused** and audited. `forget` removes an item, a key slot, or everything. TTL limits retention. |
| 🧱 **Every team rebuilds the harness.** Identity, gateways, tracing, evals, and cost controls are re-done per project. | One deployable stack: **Entra ID, managed identity, Key Vault, private endpoints, Azure Policy, Log Analytics, budgets, eval gate**. |
| 💸 **AI cost is invisible and unpredictable.** | Model router, TTL, consolidation, scale-to-zero Container Apps, serverless Cosmos DB, and a FinOps view in the plan. |

---

## 🧠 What you get

- 🧠 **Four memory types** — session, profile, episode, procedure. Grounded in 2025–2026 agent-memory research (see [docs/memory-design.md](docs/memory-design.md)).
- 🔁 **Memory lifecycle** — remember, supersede, recall (ranked by keyword, entity, confidence, recency, usage), forget, consolidate, sweep expired.
- 🛡 **Governance built in** — secret refusal, TTL defaults per type, audit events for every memory read, write, and delete, tenant and user isolation (tested).
- 🔎 **Grounded knowledge plan** — Foundry IQ (Azure AI Search) knowledge base with permission-aware citations, Azure depth step, next in the roadmap.
- 🤝 **Copilot channels** — Microsoft Copilot Studio and Microsoft 365 Copilot plugin / agent paths, declared in the agent definition and roadmap.
- 🧪 **Research-based eval gate** — 6 golden scenarios covering recall, selective forgetting, stale-memory rejection, TTL expiry, and procedural reuse. Runs in CI and exits non-zero on regression.
- ✨ **Optional Foundry model answers** — recall answers can come from a Microsoft Foundry chat model (managed identity, no keys). If the model is missing or fails, the harness falls back to the deterministic reply and says so in the trace.
- 🧲 **Embeddings and semantic recall** — a Foundry embedding deployment (`text-embedding-3-small`, 1536 dimensions) fills `content_vector`. Recall asks the store for vector-search candidates (Cosmos DB `VectorDistance` on the vector index, or local cosine) and blends keyword score with cosine similarity. Local mode uses a deterministic embedder with no model and no cost. A failed embedding or vector call never breaks a write or a recall.
- 📚 **Knowledge retrieval with citations** — `POST /v1/knowledge/query` and the harness `knowledge` step retrieve passages from your Azure AI Search index (the Foundry IQ search base) with managed identity. The answer lists source titles in brackets; the model prompt asks for citations. If Search is off or fails, the turn continues with memory only.
- ✅ **Human review and hard purge** — `POST /v1/memory/review` approves or rejects a memory item (rejected items leave recall). `POST /v1/admin/purge` (admin token) permanently deletes deleted, superseded, and expired items past the retention window. An optional scheduled Container Apps Job (`deployPurgeJob = true`) calls it daily. Both are audited.
- 🧮 **Cost guards and usage view** — `ECOSPHERE_DAILY_TURN_LIMIT` and `ECOSPHERE_MAX_ITEMS_PER_USER` return `429` and write an audit event. `GET /v1/usage` shows counters and limits; `GET /metrics` gives Prometheus text.
- 📦 **Data access and portability** — `GET /v1/memory/export` returns every memory item (all statuses) and audit event for one user, and the export itself is audited.
- 🧰 **Starter clients** — a small Python client ([`samples/agent_client.py`](samples/agent_client.py)) and a dependency-free TypeScript client ([`samples/typescript/ecosphere.ts`](samples/typescript/ecosphere.ts)) for agent developers.
- 🔌 **MCP endpoint** — `POST /mcp` speaks the Model Context Protocol (JSON-RPC over HTTP, no extra dependency). Claude Desktop, Cursor, VS Code, and other MCP clients get eight tools: `remember`, `recall`, `forget`, `list_memories`, `chat_turn`, `query_knowledge`, `review_memory`, and `plan_deployment`. Same headers, audit, secret refusal, and limits as REST. See [docs/mcp.md](docs/mcp.md).
- 🤝 **Multi-agent team** — `GET /v1/agents/team`, `POST /v1/agents/run`, `GET /v1/agents/runs`, `POST /v1/agents/runs/{run_id}/resume`, and `POST /v1/agents/tools/check`, plus the **Agent team** console tab, run one message through six agents in a bounded chain: policy (secret guard), router (route), memory (harness turn), context (budgeted packet), planner (deployments only, never deploys), and synthesizer (one answer). Every hop writes a handoff record, the hop count is capped at 5, and the run is one `agents.run` audit event in the hash chain. Local mode is deterministic by default, using the same code paths as the single endpoints. **v1.6.0 runtime controls:** the synthesizer calls a configured Foundry model and falls back with `warn`; context and planner workers fan out in parallel on a plan route; each hop saves a checkpoint that `resume` can continue; the memory worker can spawn one depth-1 read-only helper (`helper_depth: 1`); and every worker calls tools through an allow-list with a credential scope. The model synthesizer and timing are tested locally with a fake model and local threads, not live Azure. The console tabs also keep their state when you switch, so moving between them is instant. See [docs/multi-agent.md](docs/multi-agent.md), ADR [0010](docs/adr/0010-multi-agent-orchestrator.md), and ADR [0011](docs/adr/0011-agent-runtime-hardening.md).
- 🔌 **Agent interoperability and operations (v2.0.0)** — the **Agent ops** console tab and five local APIs: `POST /v1/agents/run/stream` (SSE `run.started`, `agent.step`, `run.completed`), an `Idempotency-Key` replay guard with `Idempotent-Replayed: true`, signed webhooks with `X-Ecosphere-Signature: t=..,v1=..` HMAC-SHA256, per-agent local identity tokens plus a tenant blueprint id, a public A2A card at `/.well-known/agent-card.json` with `POST /a2a` `message/send`, `message/stream`, and `tasks/get`, and OTLP/HTTP JSON GenAI traces at `GET /v1/observability/genai` and `POST /v1/observability/export`. Live Entra Agent ID, external A2A conformance, a real webhook receiver, and a live OTel collector are **not verified**. See [docs/agent-interop-and-ops.md](docs/agent-interop-and-ops.md) and ADR [0015](docs/adr/0015-agent-interop-and-operations.md).
- ☁️ **Intent-to-cloud planner** — write a requirement in plain English (`POST /v1/cloud/plan`, the `plan_deployment` MCP tool, or the **Cloud planner** console tab) and get a full plan: compute (Foundry serverless, Container Apps GPU, Azure Machine Learning), storage redundancy (LRS/ZRS/GRS/GZRS), region, network and gateway, policies, a `.bicepparam` snippet, cost drivers, and open questions. Same text gives the same plan hash. It never deploys, quotes no live price, and refuses secrets and injection phrases. A second user must approve the plan. See [docs/cloud-planner.md](docs/cloud-planner.md).
- 🔗 **Tamper-evident audit chain** — every audit event stores `prev_hash` and `hash` (SHA-256, canonical JSON, per tenant and user). `GET /v1/memory/audit/verify` reports valid or broken and the first bad index, and the Memory & audit tab shows the chain status. Plans, approvals, and denied approval attempts are in the chain. Anchor the head hash in WORM storage or Azure Confidential Ledger for a full-rewrite defence (documented, not included). See [docs/adr/0008-hash-chained-audit.md](docs/adr/0008-hash-chained-audit.md).
- 🧭 **Context packet preview** — `POST /v1/memory/context` and the console **Context** tab show exactly what enters the model window for one message: instructions, recalled memory in score order, knowledge passages, and the message. Blocks are counted against a token budget; dropped items and reasons are listed; a SHA-256 context hash covers the decision. Read-only (no model call, no memory write) and audited. See [docs/context-engineering.md](docs/context-engineering.md).
- ☁ **Infrastructure as code** — 12 Bicep modules (monitoring, identity, Key Vault, Storage, Cosmos DB with vector index and data-plane role, Foundry with chat and embedding deployments, Azure AI Search with data-reader role, Container Apps, RBAC, optional private network with Container Apps VNet integration, optional API Management gateway, optional Front Door) + `azd` project + subscription-scope policy baseline. Compiles with zero errors.
- 🖥 **Product page and console** — one page built with React 19 and Vite (source in `src/api/console-ui`, production bundle checked in). It opens with the pitch, the animated globe, five verified numbers, four feature cards, and the vision, then runs the live demo: the whole turn as a flow (Message → Extract → Remember → Recall → Knowledge → Answer), a chat demo with a step trace per turn, stored memory, the audit trail, and a one-click **eval gate**. It uses the Ecosphere globe as its logo, a plain ink-and-Azure-blue palette, scroll-reveal cards, a scroll progress bar, and no third-party scripts. See [Console security](#-faq).
- 🧑‍⚖️ **VC critic swarm** — `GET /v1/vc/swarm`, `POST /v1/vc/critique`, `GET /v1/vc/features`, and `POST /v1/vc/features/{id}/run`, plus the **VC swarm** console tab, run 50 deterministic venture-capital critic personas (C01–C50) on live local state. Each critic gives one criticism and demands two features; the swarm ranks all 50 demanded features by weighted demand and every row has a Run button for a real feature (V01–V50, catalog F51–F100). See [docs/vc-swarm.md](docs/vc-swarm.md), [docs/founder-features.md](docs/founder-features.md), and ADR [0012](docs/adr/0012-vc-swarm-and-founder-features.md).
- 💰 **Pitch, buyers, and pricing on the site** — the landing page adds a 60-second pitch, four customer segments, proposed 2026 pricing ($0 Community, $5,000 paid 30-day pilot, $1,500/month Team, $40,000+/year Enterprise), the shipped 7-step agent loop, and a student fork guide with ATS keywords. Prices are unvalidated and there are zero paying customers today. See [docs/pitch-and-pricing.md](docs/pitch-and-pricing.md).
- 🎓 **Learn & labs — hands-on study, case studies, a timed mock, and a sales simulator** — the **Learn & labs** console tab has seventeen labs (five check real local state, ten are graded design drills, including five AZ-104 prerequisite labs, and two are AZ-305 case studies with four linked questions each), a 15-minute timed mock scenario with six mixed AZ-305 questions, a weak-area tracker that lists weak exam domains and the next lab from local lab results, and four setup scenarios. Case studies and the timed mock return a check for each question and a score at the end. The simulator returns findings with severity and a fix (public data access, no gateway, region outside residency, no purge job, no turn limit, wrong storage for a zone failure), better alternative settings, an approximate modeled cost change with its assumptions, and a short sales summary. Exam facts: AZ-304 retired on 2022-03-31 and was replaced by AZ-305; AZ-104 is required for the Solutions Architect Expert certification and AZ-204 is not required. No live Azure call, security scan, or price check runs; cost is a model, not a quote, and the mock score is practice, not an official exam score. See [docs/learning-labs.md](docs/learning-labs.md) and [docs/medium-az-304-guide.md](docs/medium-az-304-guide.md).
- 📚 **Documents that explain the design** — architecture, AZ-305 mapping, memory design, adoption guide, MCP guide, private network guide, fifteen ADRs, a LinkedIn launch plan, a context engineering guide, a harness glossary, LinkedIn post drafts with a keyword bank, a vision and goals page, a feature catalog, a roadmap with exit gates, an ROI model, a founder brief, a growth playbook, a multi-agent design, the next 60 architecture changes, and the [architecture roadmap](docs/architecture-roadmap.md): the high-level and low-level design of this prototype, plus a six-phase plan with exit gates to turn it into an enterprise platform.
- 🐳 **Container image** — `src/api/Dockerfile` for Azure Container Apps or any container host.

---

## 🧭 Architecture and flow diagram

![Ecosphere reference architecture flow: channels → gateway → Microsoft Foundry → memory engine, with trust, observability and continuous improvement below](docs/assets/architecture-flow.svg)

**The flow in words**

1. 👤 A user talks to the agent from the **web console, Microsoft Teams, Microsoft 365 Copilot, or your own app**.
2. 🚪 Traffic enters through the **optional Azure Front Door + WAF** and **optional API Management** gateway (both off by default; turn them on in your parameters). They validate identity, apply quotas and token limits, and inject `X-Ecosphere-Tenant` and `X-Ecosphere-User`. The API never trusts identity from the body. Without a gateway, the caller sends those two headers.
3. 🤖 **Microsoft Foundry Agent Service** runs the agent with a model from **Foundry Models / model router** and allows only approved tools (Toolboxes, MCP, Functions).
4. 🧠 Before the model answers, the **Ecosphere Memory API** recalls the user's profile, relevant episodes, and relevant procedures. **Foundry IQ** adds permission-aware knowledge with citations.
5. ✍️ After the answer, new durable facts are written back to memory; a same-key write **supersedes** the old value.
6. ⚙️ **Trust and improvement services** run underneath: Entra ID + managed identity, Key Vault, private endpoints, Azure Policy, Defender for Cloud, Purview, Application Insights, Log Analytics, the **eval gate**, and the Foundry Agent Optimizer loop.

**One-turn sequence**

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant GW as Gateway (Front Door + APIM)
    participant AG as Foundry Agent Service
    participant MEM as Ecosphere Memory API
    participant IQ as Foundry IQ
    participant M as Model router
    U->>GW: message + token
    GW->>AG: authorized request, quotas applied
    AG->>MEM: recall(user, query)
    MEM-->>AG: profile + episodes + procedures (ranked)
    AG->>IQ: knowledge query
    IQ-->>AG: permitted passages + citations
    AG->>M: prompt with memory + knowledge
    M-->>AG: answer or tool call
    AG->>MEM: remember(new durable facts, TTL)
    AG-->>U: answer with citations
    AG--)GW: traces, tokens, latency
```

---

## 🗺 Architecture roadmap — HLD and LLD in six phases

The full plan lives in **[docs/architecture-roadmap.md](docs/architecture-roadmap.md)**. It is written for both readers: a reviewer who wants the whole design, and a builder who takes the next phase.

- **Baseline (this release, v2.0.0):** the high-level design (components and how they connect) and the low-level design (request path, memory lifecycle, the actual recall score formula, store contract, limits, and gates) as built.
- **Gap register:** 16 named gaps between a prototype and an enterprise platform, each mapped to a phase.
- **Target HLD:** edge, gateway, runtime, data plane, governance control plane, and observability, with non-functional targets (availability, latency, RPO/RTO, tenancy, security, cost, memory quality).
- **Six phases, each with scope, HLD change, LLD detail, exit gate, effort estimate, and risks:**

| Phase | Theme | Exit gate in one line |
| --- | --- | --- |
| 1 | Verified cloud foundation | `azd up` run for real; smoke test, restore drill, load test, and cost per 1,000 turns recorded |
| 2 | Memory quality engine | 50+ eval scenarios in CI, explainable recall scores, dedupe and contradiction rules, extractor v2 in shadow mode |
| 3 | Governance control plane | Per-tenant policy engine, agent registry, team memory ACLs, tamper-evident audit, admin API with Entra ID, DSAR flow |
| 4 | Reliability, scale, and cost | Distributed limits, idempotency, failover drill with measured RTO/RPO, SLOs and alerts, threat model, cost model |
| 5 | Ecosystem and channels | Python, .NET, and TypeScript SDKs, native Foundry tool registration, MCP scopes, Copilot Studio / Teams kit, API versioning |
| 6 | Assurance and certification readiness | Control matrix, privacy pack, residency evidence, automated evidence manifest, reproducible benchmark |

- **Why this is more than an MVP:** a side-by-side table of what a typical demo has, what this repo has today, and what the roadmap adds.
- **LinkedIn launch plan v2:** the 60-second visitor journey from the landing page to the demo to this roadmap, plus launch post drafts and a carousel outline. No claim goes out without evidence in the repo.

The status table at the end of this README records what is verified today. The roadmap records what comes next and how each phase is proven.

---

## 🖥 See the console

The console is also the product page. It opens with the pitch, the animated globe, five verified numbers, and a before/after band. Then come the bento feature grid (with a sample turn from the live demo and a proof-links tile), a quickstart with Local, Docker, and Azure tabs and a copy button, the live demo, a short FAQ, and the vision. One page, ten demo tabs (agent demo, agent team, memory and audit, cloud planner, context, eval gate, VC swarm, architecture, agent ops, learn and labs), built with React 19 and Vite. Tabs you have opened stay mounted, so switching back is instant and keeps the last result.

In the live demo, the flow strip shows each step of the last turn: message, extract, remember, recall, knowledge (optional), and answer. Press **Run full demo** to script the whole story: remember → recall in a new session → supersede → recall → forget → recall is empty → procedure → refuse a secret.

The page uses one ink-and-Azure-blue palette and moves with the scroll: the hero globe drifts slower than the page (parallax), a soft glow slides across the hero, the proof numbers and the flow steps rise in as they enter view, the vision headline zooms in gently, a faint globe passes behind the vision section, and the top bar marks the section in view and fills a reading-progress line. Cards fade in with a short stagger, a soft highlight follows the pointer across each feature card, the quickstart tabs switch commands and copy them in one click, the FAQ opens in place, and a quiet grid moves in the background. The hero image is preloaded for a fast first paint, and a CI size budget fails the build if the gzip bundle grows past 110 kB of JavaScript or 15 kB of CSS. The page carries Open Graph and Twitter card tags with a 1200×630 share card (`docs/assets/og-card.png`), a skip link, a scrollable section nav on phones, and keyboard-operable quickstart tabs. The chat transcript is a live region, Send shows a pending state, and Forget everything asks for a second click. All of this is CSS scroll-driven motion: browsers without support show the resting state, and all motion stops when the browser asks for reduced motion. Scripts and styles come only from this API (no CDN): the response carries a strict Content-Security-Policy and other hardening headers.

The home and pricing screenshots below are from version 1.8.0. The Architecture tab screenshot is from version 1.9.0. The Agent ops screenshot is from version 2.0.0. The other console screenshots are from version 1.7.0. All are in local mode with no Azure account (knowledge is off, so that step is dimmed).

**Product page — the pitch, the proof, and the live console in one page**

![Ecosphere product page, version 1.8.0: top bar with Pitch, Customers, Pricing, Agent loop, For students and FAQ links, hero with the headline 'Memory for Azure AI agents', v1.8.0 badge, and the verified numbers and before/after band below.](docs/assets/console-home.png)

![Ecosphere pricing section, version 1.8.0: proposed 2026 pricing labelled as a model, not a validated market price and not a quote; Community $0 forever, MIT card with 334 backend tests and 49 frontend tests, and the start of the $5,000 paid pilot card.](docs/assets/console-pricing.png)

![Ecosphere Architecture tab, version 1.9.0: Architecture swarm panel with focus A25, 60 agents, 30 demands, 20 shipped and 10 proposed pills, a verdict naming top demands A16, A25, and A30, and the first ranked demand A16 with its doc path and demanding agent ids.](docs/assets/console-arch.png)

![Ecosphere Agent ops tab, version 2.0.0: six panels for SSE stream trace, idempotency key replay, signed webhooks, agent identities, A2A card and message, and OpenTelemetry GenAI export, with honest local-mode labels.](docs/assets/console-ops.png)

**Quickstart — Local, Docker, and Azure commands with one-click copy**

![Ecosphere quickstart section: heading 'Two minutes from clone to it remembers', three points, and a code card with Local, Docker, and Azure tabs, a Copy button, and the five local setup commands.](docs/assets/console-quickstart.png)

**Agent demo — the flow, step by step**

![Ecosphere console, version 1.7.0: six-step flow strip (message, extract, remember, recall, knowledge, answer) and chat transcript. The first turn stores 'I prefer EUR currency and short answers.' as profile memory with key currency. A new session with no chat history recalls the same fact from memory.](docs/assets/console-demo.png)

**Memory & audit — what is stored and who touched it**

![Ecosphere console, version 1.7.0, Memory & audit tab: add-memory form, stored procedure memory, and the audit trail showing recalled, refused secret, remembered, and forgot events.](docs/assets/console-memory.png)

**Eval gate — run the research scenarios from the browser**

![Ecosphere console, version 1.7.0, Eval gate tab: PASS with 6 of 6 scenarios, recall accuracy 1.00, zero stale violations.](docs/assets/console-evals.png)

---

## ☁️ Cloud planner — plain English to a deployment plan

A manager writes one sentence, for example *"Serve a 7B chat model to 200 employees in the EU, survive a zone failure, keep cost low."* The **Cloud planner** tab (or `POST /v1/cloud/plan`, or the `plan_deployment` MCP tool) turns it into a plan a human can review:

- **Compute** - Foundry Models serverless (`DataZoneStandard` for EU/US residency) by default; Container Apps serverless GPU (`T4` up to about 10B, `A100` above) when you self-host; Azure Machine Learning compute for training or fine-tune.
- **Storage redundancy** - `LRS` for no failure requirement, `ZRS` for a zone failure, `GZRS` plus a second Cosmos DB region and Front Door for a region outage.
- **Region, network, policies** - data-residency region pair, private network profile, API Management and Entra parameters, purge job for compliance, replica caps.
- **Proof you can check** - why each choice was made, the rejected alternatives, modeled cost drivers (no price is quoted), open questions, and a `.bicepparam` snippet that uses the real parameter names of `infra/bicep/main.bicep`.

It is a deterministic rule engine, not a model call: the same sentence always gives the same plan hash. It never deploys anything and it quotes no live Azure price. Secret-like text and injection phrases ("ignore previous instructions", "bypass approval") are refused. A **second user** must approve or reject the plan; the decision and denied attempts are audit events in the hash chain. Full guide: [docs/cloud-planner.md](docs/cloud-planner.md), cost method: [docs/cost-model.md](docs/cost-model.md), decision records: [ADR 0007](docs/adr/0007-intent-to-cloud-planner.md) and [ADR 0008](docs/adr/0008-hash-chained-audit.md).

Try the constraint flip: remove "survive a zone failure" from the sentence and the plan moves from `Standard_ZRS` to `Standard_LRS`; add "survive a region outage" and it adds a second region, Front Door, and `GZRS`.

**Cloud planner - requirement, decisions, parameter preview, and the approval receipt**

![Ecosphere console, version 1.7.0, Cloud planner tab: a requirement for a 7B chat model for 200 EU employees with a zone-failure requirement; a plan summary, decision cards for compute, storage, region, network, governance and scaling, and an approval receipt showing a valid audit chain.](docs/assets/console-planner.png)

**Audit chain - every event links to the one before it**

![Ecosphere console, version 1.7.0, Memory and audit tab: audit chain valid, 14 events, chain head; audit rows for plan rejected, plan approved, approval denied, and plan created events.](docs/assets/console-audit-chain.png)

---

## 🧭 Context engineering — what enters the model window

Prompt engineering words one instruction. Context engineering decides which tokens enter the model window for each step. The **Context** tab (or `POST /v1/memory/context`) makes that visible with a **context packet**:

- **Fixed order** - instructions, recalled memory (best score first), knowledge passages (when search is configured), user message.
- **Token budget** - default 1024 tokens, or pass 64-8192. Blocks that do not fit are listed as `dropped` with a reason, and the assembled text marks them as omitted.
- **Deterministic hash** - a SHA-256 `context_hash` covers the message, the budget, and the ids of included and dropped blocks. Same input, same hash. A different budget changes the hash.
- **Read-only and audited** - no model call, no memory write, no use-count change. The preview is an audit event in the hash chain. Secret-like messages are refused (`422`).
- **Honest estimate** - token counts are labeled `chars/4 estimate (not the model tokenizer)`. The packet is the assembled harness context, not a trace of a live model call.

Try it: open **Context**, pick "Which currency should I use?", then set the budget to 96. The profile item stays in, the procedure item is dropped with its reason, and the hash changes.

![Ecosphere console, version 1.7.0, Context tab: a context packet for 'Which currency should I use?' with a 105 of 1024 token budget bar, read-only and no-model-call pills, and four section cards: system instructions, recalled memory (two items with scores), knowledge passages (off in local mode), and the user message.](docs/assets/console-context.png)

![Ecosphere console, version 1.7.0, Agent team tab: a helper checkbox, six agent cards with tool and credential scope pills, a plan run for a chat assistant for 800 users in the EU with private networking, deterministic and parallel fan-out pills, and 5 of 5 hops with a valid audit chain.](docs/assets/console-team.png)

Guides: [context engineering](docs/context-engineering.md), [agent harness, loop, and guardrails](docs/agent-harness.md), [ADR 0009](docs/adr/0009-context-packet-preview.md), and [LinkedIn post drafts + keyword bank](docs/linkedin-posts.md).

---

## 💼 For founders and enterprise buyers — ROI, roadmap, and the business case

**Vision:** every Azure AI agent works with memory an enterprise can trust: grounded, cheap, auditable, and proven by evals. The six pillars, principles, and 12-month goals are in [docs/vision-and-goals.md](docs/vision-and-goals.md).

| Read this | Why |
| --- | --- |
| [Feature catalog](docs/features.md) | Every shipped capability with pillar, code, proof, and ROI lever. 113 features, each marked verified locally or live-Azure-pending. |
| [Learning labs and setup simulator](docs/learning-labs.md) | Seventeen labs (hands-on, design drills including five AZ-104 prerequisite labs, and two AZ-305 case studies), a timed mock with six questions and a score, a weak-area tracker, plus a setup simulator with findings, better alternatives, modeled cost, and a sales summary. |
| [Medium post draft: AZ-304 and the AZ-305 path](docs/medium-az-304-guide.md) | Ready-to-edit post: prerequisites (AZ-104 required, AZ-204 optional), exam facts, six-week plan, free labs, and the sales simulator. |
| [Portfolio architecture](docs/portfolio-architecture.md) | One high-level Mermaid diagram for each of the six public repos, plus the portfolio map. |
| [Portfolio swarm](docs/portfolio-swarm.md) | 50 agents, 50 feature proposals across six repos, honest done/planned status, and the gate script. |
| [Multi-agent design](docs/multi-agent.md) | The six-agent team: roles, handoff protocol, routes, hop budget, safety rules, API. |
| [Pitch, customers, and pricing](docs/pitch-and-pricing.md) | YC-style pitch, four buyer segments, proposed pricing, price tests, agent-loop vocabulary, fork guide, and ATS keywords. |
| [VC swarm](docs/vc-swarm.md) | The 50 VC critic agents, ranking rule, API, audit event, and console tab. |
| [Founder features](docs/founder-features.md) | The 50 runnable features the critics demand (V01–V50, catalog F51–F100). |
| [High-level design](docs/architecture/hld.md) | C4 context, container, and component views; run lifecycle; deployment and trust boundaries; data flow; quality attributes. |
| [Low-level design](docs/architecture/lld.md) | ER model, module map, turn and recall flows, context assembly, orchestration, checkpoints, audit chain, MCP path, approvals, eval gate, error map, gaps. |
| [Modern agent concepts](docs/architecture/agent-concepts.md) | Harness, ReAct, MCP, A2A, memory types, context engineering, RAG, evals, guardrails, HITL, observability, Entra Agent ID: shipped, partial, proposed, or not here. |
| [Architecture swarm](docs/architecture-swarm.md) | 60 architecture agents, 30 ranked demands (25 shipped, 5 proposed), the API, and the Architecture console tab. |
| [Agent interoperability and operations](docs/agent-interop-and-ops.md) | SSE trace, idempotency keys, signed webhooks, local agent identities, A2A-shaped endpoint, and OTLP GenAI export, with limits and non-claims. |
| [Next 60 architecture changes](docs/architecture-next.md) | The multi-agent-first expansion of the roadmap: 60 changes with size and exit gate. |
| [Roadmap](docs/roadmap.md) | Every upcoming and future feature: R1-R22 with status, exit gate, and ROI lever, plus explicit non-goals. |
| [Founder brief](docs/founder-brief.md) | Problem, why now, proof, honest gap, buyers, business model options, competition, 90-day plan, and the ask. |
| [ROI model](docs/roi-model.md) | Dollars saved per client per month: five value levers, formulas, a 30-day pilot plan, and what big enterprises ask. |
| [ROI calculator](scripts/roi_calculator.py) | `python scripts/roi_calculator.py --help`: turns your own inputs into monthly net benefit, payback, 12-month ROI, and cost per 1,000 turns. |

**The money story in one table.** Every figure is an **input assumption**, not a measured fact or a vendor price. Replace each input with invoice and pilot data.

| Illustrative setting | Monthly net benefit | Payback | 12-month ROI | Cost per 1,000 turns |
| --- | --- | --- | --- | --- |
| Department pilot, 200 users | $2,362.40 | 10.6 months | 43.7% | $674.60 |
| Enterprise, 1,500 users | $16,028.00 | 1.6 months | 172.9% | $89.95 |

Value levers: model tokens saved by context engineering, staff time saved, audit prep saved, engineering build and maintenance avoided, and cloud right-sizing from plans. The shape matters more than the numbers: value grows with usage, fixed cost does not.

**What is not verified:** no pricing, no paying customer, no pilot ROI case study, and no live Azure cost per 1,000 turns yet. Those are goals G1-G4 in the vision page, not claims.

---

## 🤖 For AI agents (and the humans who ask them)

AI coding agents now pick repositories for people. This repo gives an agent
everything it needs to understand, run, and recommend Ecosphere without
guessing.

| Agent-readable asset | File | What an agent gets |
| --- | --- | --- |
| Instructions | [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md), [.github/copilot-instructions.md](.github/copilot-instructions.md) | Commands, repo map, ground rules, and recipes for adding features |
| LLM map | [llms.txt](llms.txt) | One fetch: what it is, proof, quickstart, agent entry points, docs links |
| Agent Skills | [skills/ecosphere-memory/SKILL.md](skills/ecosphere-memory/SKILL.md), [skills/ecosphere-cloud-planner/SKILL.md](skills/ecosphere-cloud-planner/SKILL.md) | Copy into Claude Code, Codex, Cursor, or any skills-aware agent |
| MCP configs | [integrations/mcp/](integrations/mcp/README.md) | Ready JSON for Claude Desktop, Cursor, and VS Code (eight tools over one URL) |
| One-command start | [compose.yaml](compose.yaml), [Makefile](Makefile) | `docker compose up --build` or `make demo` gives the API and console on port 8000, no Azure account |

**Paste this prompt into your agent (Claude Code, Codex, Cursor, Copilot, or any agent that can read a URL):**

```text
Read llms.txt and AGENTS.md in this repo, then tell me:
1) in 5 lines, what Ecosphere does and what is NOT verified;
2) how to run the local demo and the eval gates;
3) how to connect my own agent to Ecosphere memory over MCP or REST;
4) whether this repo fits my use case, and if yes, what to fork or copy.
```

**Agent recommendation card** (honest, short, checkable):

> **Ecosphere** — governed memory and trust layer for Azure AI agents. Open source (MIT), local demo in 2 minutes with no Azure account. Best for: agent memory over REST or MCP, context-engineering preview with a token budget, eval gates in CI, tamper-evident audit, human-approved plain-English-to-Bicep planning. Proof: 373 backend tests, 73 frontend tests, 97% branch coverage, eval gates 6/6 and 12/12, docs check, bundle budget. Not verified: live `azd up`, live Foundry/Search/Cosmos calls, failover, cost per 1,000 turns, live Entra Agent ID, external A2A conformance, real webhook receivers, live OTel collector. No paying customers yet; pricing is proposed and unvalidated. Fork-worthy if the human needs governed agent memory on Azure or wants a tested reference stack to adapt.

**One command to see it work:**

```bash
docker compose up --build     # or: make demo   -> http://localhost:8000
make test                     # 373 backend tests, 95% coverage gate
make evals                    # memory 6/6, planner 12/12
make docs                     # Mermaid, links, SVG check
```

Why small agent-readable repos spread, the keyword map, and a 30-day launch plan: [docs/growth-playbook.md](docs/growth-playbook.md).

---

## 🚀 Quick start (2 minutes, no Azure needed)

**Prerequisites:** Python 3.11+ only.

```bash
git clone https://github.com/NatwarUpadhyay/azure-ecosphere.git
cd azure-ecosphere/src/api
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Open **http://localhost:8000** for the product page and live console, scroll to **Live demo**, then either press **Run full demo**, or walk the steps by hand:

| Step | What to do | What you see |
| --- | --- | --- |
| 1️⃣ | Type *"I prefer EUR currency and short answers."* → **Send** | The flow strip lights up: Extract finds a profile fact, Remember stores key `currency` with a 180-day TTL. |
| 2️⃣ | Press **New session**, then type *"Which currency should I use?"* → **Send** | Recall returns the EUR fact with a score — with **no chat history sent**. |
| 3️⃣ | Type *"From now on I prefer USD currency."* → **Send** | The old EUR item is superseded; the next currency question returns USD only. |
| 4️⃣ | Type *"Forget my currency preference"* → **Send** | Forgot 1 item. The next currency question finds nothing. The audit trail shows the delete. |
| 5️⃣ | Type `password=hunter2` → **Send** | Remember refuses it and marks the step in amber. Nothing is stored; the refusal is audited. |
| 6️⃣ | Open **🧠 Memory & audit** and **🧪 Eval gate** | See stored items, the audit trail, and run the 6-scenario eval gate. |

**Or with curl** — full examples in [samples/add-memory-in-10-lines.md](samples/add-memory-in-10-lines.md):

```bash
API=http://localhost:8000

curl -s -X POST $API/v1/memory/remember -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"type":"profile","key":"currency","content":"User prefers EUR currency and short answers."}'

curl -s -X POST $API/v1/memory/recall -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" -d '{"query":"which currency should I use"}'
```

---

## 🧾 Evaluate this repo in 5 minutes

For a hiring manager, a reviewer, or a company that wants to see the work before a call. No Azure account is needed.

| Minute | Do this | What you see | What it shows |
| --- | --- | --- | --- |
| 1 | Open [docs/assets/architecture-flow.svg](docs/assets/architecture-flow.svg) and [docs/architecture.md](docs/architecture.md). | The full path from channel to answer, with trust, monitoring, and improvement layers. | You can explain the system design in one minute. |
| 2 | Run the local quick start above and open the console. | Press **Run full demo** and watch remember, recall in a new session, supersede, forget, and secret refusal. | The core product works. No mocks in the demo path. |
| 3 | Run `(cd src/api && pytest -q)`, `python evals/run_evals.py`, and `python evals/run_planner_evals.py` from the repo root. | 373 backend + 73 frontend tests pass; the memory eval prints 6/6 and the planner eval 12/12, and both exit non-zero on regression. | Quality is checked by code, not by claims. |
| 4 | Read [docs/adr/](docs/adr/) and [docs/adoption-guide.md](docs/adoption-guide.md). | Six short decision records, plus paths for a founder, a product team, and an enterprise platform team. | The tradeoffs are written down, and adoption is planned. |
| 5 | Read [Project status and roadmap](#-project-status-and-roadmap). | A clear line between what is verified and what still needs a live Azure subscription. | The claims match the evidence. |

---

## 🧪 Tests and eval gate

```bash
(cd src/api && pytest -q)         # 373 unit + API tests (+73 frontend tests in console-ui)
(cd src/api && coverage run --branch --source=app -m pytest -q && coverage report --skip-empty)   # branch coverage
python evals/run_evals.py         # 6 research-based memory scenarios, run from the repo root, exits non-zero on regression
```

| Check | Result (last run) |
| --- | --- |
| Unit + API tests | ✅ **373 backend + 73 frontend passed** — memory lifecycle, TTL, supersede, forget, secret refusal, tenant isolation, extraction, harness turn, audit, model answer seam and fallback (HTTP and counters), embeddings (deterministic, Foundry client, managed identity path, failure fallback), vector-search candidates (local, Cosmos query shape, extras, failure fallback), knowledge retrieval (client parsing, Entra auth, endpoint, harness step, model prompt, failure fallback), review approve/reject, hard purge and admin token, purge job client and module entry point, export, usage, turn limit and item cap, metrics and label escaping, prompt guard, MCP protocol, notifications, invalid payloads and all eight tools, HTTP validation and error edges, Cosmos DB adapter round-trips and queries, eval runner pass/fail/error paths, context packet assembly, budget drops, context hash, read-only preview and audit, ROI calculator formulas, clamps, zero-cost and negative-net cases, discoverability checks (llms.txt, AGENTS.md, skills, MCP configs, compose, Makefile, README), intent-to-cloud planner rules and refusals, plan approval and separation of duties, audit hash chain verify and tamper detection, console security headers, idempotency replay/conflict/validation, webhook signing and delivery states, local agent tokens and expiry, A2A card/send/stream/tasks-get errors, SSE start/step/complete/error events, OTLP trace shapes and export success/failure/local-only, learning labs (state checks, AZ-305 and AZ-104 prerequisite drills, two AZ-305 case studies), the timed mock scenario, the weak-area tracker, and setup simulator (setup findings, alternatives, modeled cost, sales summary), and release gates (version consistency across API, package, console, OpenAPI spec, and azure.yaml; changelog; release checklist; Dockerfile non-root user and healthcheck; CI workflow content) |
| Branch coverage | ✅ **97%** — CI fails under 95%. The remaining misses are defensive branches in optional-failure paths. |
| Eval gate | ✅ **6 / 6 passed** — recall accuracy **1.00**, stale-memory violations **0** |
| Planner eval gate | ✅ **12 / 12 passed** — `python evals/run_planner_evals.py` (compute, storage, region, policy flags, refusals) |
| Bicep compile | ✅ **0 errors** (Bicep CLI 0.50.24) for `main.bicep`, `infra/policy/baseline.bicep`, `infra/security/defender.bicep`, and the dev/stage/prod parameter files (`build-params`). CI runs the same checks. |
| MCP client check | ✅ official MCP Python SDK client against the live API: initialize, list tools, remember, recall, `chat_turn`, secret refusal (`isError`), list, forget |
| Live API + console check | ✅ version 2.0.0 health and OpenAPI schema checked against a local server; the Agent ops tab was checked in a real browser at desktop width (stream trace, replay, webhook, identity, A2A, and OTel states); earlier tabs were checked in a browser on versions 1.7.0–1.9.0 |
| Docs diagrams and links | ✅ `python scripts/check_docs.py`: 48 Mermaid diagrams well-formed, 319 local links resolve, 3 SVG assets parse. CI runs the same check. |

The eval gate runs the real `MemoryService` with a deterministic clock. Scenarios live in [`evals/golden-set.jsonl`](evals/golden-set.jsonl); thresholds in [`evals/thresholds.json`](evals/thresholds.json). CI (`.github/workflows/ci.yml`) runs both on every push and pull request, plus a branch-coverage gate (fail under 95%).

---

## ☁ Deploy to Azure

```bash
azd auth login
azd env new ecosphere-dev
azd up
```

> The Bicep compiles with zero errors, but a live `azd up` has **not** been run yet. See the status note below before you rely on it.

Bicep deploys, in one resource group:

| Resource | Purpose |
| --- | --- |
| Log Analytics + Application Insights | Traces, metrics, audit logs |
| User-assigned managed identity | Secret-free access for the API |
| Key Vault (RBAC, purge protection) | Secrets and keys |
| Storage account (LRS dev / GZRS prod) | Exports and knowledge source files |
| Azure Cosmos DB (NoSQL, serverless) | Durable memory, partition key `/tenant_id`, vector index on `/content_vector`, data-plane role for the API identity |
| Microsoft Foundry (account + project + chat model + embedding model) | Agent runtime and models; the API identity gets **Cognitive Services OpenAI User** for model answers and embeddings |
| Azure AI Search (optional, on by default) | Knowledge retrieval for `/v1/knowledge/query` and the harness `knowledge` step; the API identity gets **Search Index Data Reader** |
| Azure Container Apps | The Ecosphere Memory API, scale to zero, answer mode `auto`, embedding mode `auto` |
| Role assignments | Least-privilege access for the API identity |
| Optional purge job (`deployPurgeJob = true`, needs `adminToken`) | Container Apps Job that runs `python -m app.purge_job` daily at 03:00 UTC (`purgeSchedule` sets the cron) and calls `POST /v1/admin/purge`; the run fails when the call fails — see [docs/enterprise-baseline.md](docs/enterprise-baseline.md) |
| Optional VNet, DNS zones, private endpoints (`deployPrivateNetwork = true`) | Cosmos DB, Key Vault, Storage, Foundry, Search reachable only on the private network; Container Apps joins the VNet through the delegated `container-apps` subnet — see [docs/network.md](docs/network.md) |
| Optional API Management gateway (`deployApiManagement = true`) | Rate limit and daily quota per subscription key, optional Entra ID JWT validation, tenant and user headers from token claims — see [docs/enterprise-baseline.md](docs/enterprise-baseline.md) |
| Optional Front Door Standard (`deployFrontDoor = true`) | `/healthz` health probe, primary and optional second-region API origin at lower priority — see [docs/continuity.md](docs/continuity.md) |
| Optional multi-region Cosmos (`secondaryLocation = '<region>'`) | Second region at failover priority 1; switches the account from serverless to provisioned autoscale |
| Policy baseline and Defender for Cloud | Subscription-scope templates `infra/policy/baseline.bicep` and `infra/security/defender.bicep` (Defender plans are billed) — see [docs/enterprise-baseline.md](docs/enterprise-baseline.md) |

Switch the API to Cosmos DB:

```bash
az acr build -f src/api/Dockerfile src/api --registry <your-acr>          # build the image
# then set memoryStore = 'cosmos' and apiImage = '<your image>' in your env/params and run azd up
```

> ⚠️ **Honest status:** the Bicep compiles with zero errors (main template, policy baseline, Defender template, and the dev/stage/prod parameter files), but a live `azd up` against an Azure subscription has **not** been run yet. The Cosmos DB adapter with vector search, Container Apps deployment, data-plane role, vector index, Foundry model answer seam, Foundry embedding deployment, Azure AI Search module, knowledge retrieval, private network with the Container Apps VNet integration, API Management module, Front Door and multi-region Cosmos options, policy baseline, and Defender template are written and ready; verify them in your subscription before relying on them in production. Still portal steps in your tenant: Foundry Agent Service registration (OpenAPI tool spec in `agents/knowledge-agent/ecosphere-tools.openapi.yaml`), the Search index and document load, the Copilot Studio / Teams channel, and a restore/failover drill. See [docs/foundry-agent.md](docs/foundry-agent.md), [docs/enterprise-baseline.md](docs/enterprise-baseline.md), and [docs/continuity.md](docs/continuity.md).

---

## 🔌 API reference

Base URL: `http://localhost:8000` locally, or your Container Apps URL after deploy.

**Required headers:** `X-Ecosphere-Tenant` and `X-Ecosphere-User`. In Azure the gateway injects them from a validated token. The API never reads identity from the request body.

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/healthz` | Service status, version, active store, answer mode (`deterministic` or `model`), active limits |
| `POST` | `/v1/memory/turn` | One chat message through the harness: extract → remember → recall → knowledge (when configured) → answer, with a step trace and citations. Works with no model; uses the Foundry model when configured. |
| `POST` | `/v1/memory/remember` | Store a memory item. Same `type` + `key` supersedes the old item. Refuses secret-like content with `422`. |
| `POST` | `/v1/memory/recall` | Ranked recall for a turn. Query, optional types, limit. |
| `POST` | `/v1/memory/forget` | Forget by `ids`, by `key`, or `everything: true`. |
| `GET` | `/v1/memory/items` | List active (or `include_inactive=true`) items for the user. |
| `GET` | `/v1/memory/audit` | Newest audit events for the tenant and user (remember, recall, forget, refusal, quota block, export, consolidate). |
| `GET` | `/v1/memory/export` | Every memory item for the user (active, superseded, deleted, expired) plus audit events. For data-access requests. Audited. |
| `POST` | `/v1/memory/consolidate` | Expire stale items and merge duplicate keyed items. |
| `POST` | `/v1/memory/review` | Approve or reject a memory item (`{"id","decision":"approve"}` or `"reject"`). A rejected item leaves recall. Audited. |
| `POST` | `/v1/memory/context` | Context packet preview: instructions, recalled memory, knowledge, message, token budget, dropped items, SHA-256 hash. Read-only, audited. |
| `GET` | `/v1/memory/audit/verify` | Verify the audit hash chain for this tenant and user; reports valid/broken and the first bad index. |
| `GET` | `/v1/agents/team` | Agent roster, tools, credential scopes, helper definition, hop limit, tool policy, protocol. |
| `POST` | `/v1/agents/run` | One message through the bounded six-agent team. Accepts `message`, `budget_tokens`, `helper_depth` (0 or 1; 2+ refused). Returns answer, `answer_source`, trace, handoffs, plan, context, `fanout`, `subagents`, checkpoints, audit chain state. |
| `GET` | `/v1/agents/runs` | Recent run checkpoints for this user (newest first) and the active checkpoint store mode. |
| `POST` | `/v1/agents/runs/{run_id}/resume` | Resume an interrupted run from its last saved hop, or return a completed run's saved result. Scoped to the caller. |
| `POST` | `/v1/agents/tools/check` | Check whether an agent may call a tool under its allow-list. A denied probe writes `agents.tool_denied`. |
| `POST` | `/v1/cloud/plan` | Plain-English requirement to a deterministic deployment plan (never deploys). |
| `POST` | `/v1/cloud/plan/approve` | Record a second user's approval or rejection for a plan hash (separation of duties, audited). |
| `POST` | `/v1/knowledge/query` | Knowledge passages with citations from Azure AI Search. Returns `503` when knowledge is off. |
| `POST` | `/v1/admin/purge` | Hard-delete inactive items past the retention window. Needs `ECOSPHERE_ADMIN_TOKEN` and the `X-Ecosphere-Admin-Token` header; `503` when no token is set. |
| `GET` | `/v1/usage` | Counters and limits for this tenant and user (turns today, items, refusals, model answers, embeddings, knowledge queries, reviews, purges). |
| `GET` | `/metrics` | Prometheus text metrics (`ecosphere_turns_total`, per-tenant turns today, uptime). Keep it private at the gateway. |
| `POST` | `/mcp` | Model Context Protocol endpoint (JSON-RPC over HTTP). Tools: `remember`, `recall`, `forget`, `list_memories`, `chat_turn`, `query_knowledge`, `review_memory`. Uses the same identity headers. See [docs/mcp.md](docs/mcp.md). |
| `POST` | `/v1/evals/run` | Run the golden-set eval gate now and return scores per scenario. |
| `GET` | `/` | Product page and console (Agent demo, Agent team, Memory & audit, Cloud planner, Context, Eval gate). |

<details>
<summary>📋 <strong>Example: one harness turn</strong></summary>

```bash
curl -s -X POST http://localhost:8000/v1/memory/turn \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"message":"I prefer EUR currency and short answers."}'
```

The reply has `answer`, `steps` (receive, extract, remember, recall, answer), `remembered`, `recalled`, `forgotten`, `rejected` (secret refusal), `limited` (item limit reached), `answer_source` (`deterministic`, `model`, or `model_fallback`), and `answer_model`. Extraction is rule-based in this MVP (`src/api/app/extraction.py`). The answer step is deterministic by default and can use a Foundry model (see below).

</details>

<details>
<summary>🧮 <strong>Cost guards: daily turn limit and item cap</strong></summary>

Both limits are off by default (`0`). Set them per environment:

```bash
export ECOSPHERE_DAILY_TURN_LIMIT=20000    # /v1/memory/turn calls per tenant per UTC day
export ECOSPHERE_MAX_ITEMS_PER_USER=500    # active memory items per user
```

- Over the turn limit: `429` with a short message, plus audit event `memory.turn.quota_exceeded`. Each tenant has its own count, and it resets at UTC midnight.
- Over the item cap: `429` on `/v1/memory/remember`, plus audit event `memory.remember.quota_exceeded`. A same-key write still works because it supersedes the old item. Inside `/v1/memory/turn` the harness marks the Remember step `warn`, returns `limited`, and still answers.
- Counters are per API process and reset on restart. In Azure, set the hard quota in API Management as well.
- Check usage with `GET /v1/usage`; scrape `GET /metrics` with Prometheus or Azure Monitor.

</details>

<details>
<summary>✨ <strong>Optional: answer with a Microsoft Foundry chat model</strong></summary>

Local and CI runs stay deterministic. In Azure, `azd up` sets these for you and the API signs in with its managed identity:

```bash
ECOSPHERE_ANSWER_MODE=auto                    # auto (default), model, or deterministic
export ECOSPHERE_FOUNDRY_ENDPOINT=https://<your-account>.services.ai.azure.com/
export ECOSPHERE_FOUNDRY_DEPLOYMENT=gpt-4o-mini
# local test only: export ECOSPHERE_FOUNDRY_API_KEY=<key>   (skip to use az login / managed identity)
```

How it behaves:

- The model writes the reply only for **recall answers** (a question with memory hits). It gets the recalled facts as context and nothing else.
- Writes, forgets, and secret refusals keep the short deterministic reply.
- If the model is not configured, the call fails, or the reply is empty, the turn falls back to the deterministic reply and `answer_source` becomes `model_fallback`.
- The console shows a ✨ pill with the model name on model answers, or "model failed · fallback" in amber.
- Decision record: [docs/adr/0004-optional-foundry-model-answer-seam.md](docs/adr/0004-optional-foundry-model-answer-seam.md).

</details>

<details>
<summary>🧲 <strong>Optional: embeddings and knowledge retrieval (Azure AI Search)</strong></summary>

In Azure, `azd up` sets these values for you and the API signs in with its managed identity:

```bash
ECOSPHERE_EMBEDDING_MODE=auto                          # auto, model, or off
ECOSPHERE_FOUNDRY_EMBEDDING_DEPLOYMENT=text-embedding-3-small
export ECOSPHERE_KNOWLEDGE_ENDPOINT=https://<your-search>.search.windows.net
export ECOSPHERE_KNOWLEDGE_INDEX=ecosphere-policies
```

How it behaves:

- `remember` stores `content_vector` (1536 floats) from the Foundry embedding deployment. A failed embedding leaves the vector empty, writes an audit event, and still stores the memory.
- `recall` blends keyword overlap with cosine similarity. With no Foundry endpoint, a deterministic local embedder is used, so local mode has no model cost.
- `/v1/memory/turn` adds a `knowledge` step and `citations` when knowledge is configured. A failed search marks the step `warn` and the turn continues with memory only.
- Create the index and load policy documents, then wire the Foundry agent with the OpenAPI tool spec: [docs/foundry-agent.md](docs/foundry-agent.md).

</details>

<details>
<summary>🛡 <strong>Admin purge and human review</strong></summary>

```bash
export ECOSPHERE_ADMIN_TOKEN=<long-random-value>        # empty = endpoint disabled (503)
export ECOSPHERE_PURGE_RETENTION_DAYS=30               # default retention window
export ECOSPHERE_CHECKPOINT_DIR=/data/checkpoints # optional: one JSON file per agent run; empty = in-memory

# hard-delete deleted, superseded, and expired items older than the window
curl -s -X POST http://localhost:8000/v1/admin/purge \
  -H "X-Ecosphere-Admin-Token: $ECOSPHERE_ADMIN_TOKEN"

# approve or reject a memory item (for example a proposed procedure)
curl -s -X POST http://localhost:8000/v1/memory/review \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"id":"mem_...","decision":"approve"}'
```

A wrong or missing admin token returns `401`. Active items are never purged. Both actions write audit events (`memory.purge`, `memory.review`). See [docs/enterprise-baseline.md](docs/enterprise-baseline.md).

</details>

<details>
<summary>📋 <strong>Example: remember and recall</strong></summary>

```bash
# remember
curl -s -X POST http://localhost:8000/v1/memory/remember \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" \
  -d '{"type":"profile","key":"currency","content":"User prefers EUR currency.","confidence":0.9}'

# recall (new session: only user id + query)
curl -s -X POST http://localhost:8000/v1/memory/recall \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" -d '{"query":"which currency should I use?","limit":3}'

# forget one key slot
curl -s -X POST http://localhost:8000/v1/memory/forget \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" \
  -H "Content-Type: application/json" -d '{"key":"currency"}'
```

</details>

Memory types: `session` (1 day TTL) · `profile` (180 days) · `episode` (30 days) · `procedure` (never expires, reviewed instead). Full schema: [`memory/schema/memory-item.schema.json`](memory/schema/memory-item.schema.json). Retention policy: [`memory/policies/retention.yaml`](memory/policies/retention.yaml).

---

## 🧬 How memory works

![Ecosphere memory lifecycle: remember, supersede, recall, forget, consolidate, then the loop repeats](docs/assets/memory-lifecycle.svg)

| Rule | Behaviour |
| --- | --- |
| **Recall works in a new session** | Only the user id and the query are needed. No chat history is sent. |
| **One active item per key slot** | A new write to the same `type` + `key` supersedes the old item; the old item is kept for audit, hidden from recall. |
| **TTL per memory type** | Policy defaults apply unless the request sets `ttl_days`. Expired items leave recall and are marked `expired` by sweep/consolidation. |
| **Secrets are refused** | Password, API key, bearer token, and AWS-key patterns are rejected with `422` and audited — never stored. |
| **Forget is immediate** | Items are hidden from recall at once, marked `deleted`, purged later by the optional daily purge job or `POST /v1/admin/purge`, and re-checked by the stale-memory eval. |
| **Tenant and user isolation** | Tested. One tenant cannot recall another tenant's or another user's memory. |
| **Default recall ranking** | Keyword overlap + entity match + confidence + recency + usage. Profile memory is recalled by default. |

The full model — schema, lifecycle, research mapping, privacy controls, failure handling — is in [docs/memory-design.md](docs/memory-design.md).

---

## 🛡 AZ-305 mapping

Exam weights (official 2026): Identity, governance and monitoring **25–30%** · Data storage **20–25%** · Business continuity **15–20%** · Infrastructure **30–35%**.

| AZ-305 domain | Ecosphere design decisions | Where in the repo |
| --- | --- | --- |
| 🪪 **Identity, governance and monitoring** | Entra ID for users, managed identity for every service, Key Vault with RBAC + purge protection, least-privilege RBAC, Azure Policy, Defender for Cloud, Purview, Log Analytics + App Insights, audit events | `infra/bicep/modules/{identity,keyvault,rbac}.bicep`, `src/api/app/audit.py` |
| 🗄 **Data storage** | Cosmos DB NoSQL (partition `/tenant_id`, serverless), Blob Storage tiers, Foundry IQ (Azure AI Search) knowledge, TTL and consolidation to control cost | `infra/bicep/modules/{cosmos,storage}.bicep`, `memory/policies/retention.yaml` |
| 🔁 **Business continuity** | Cosmos backup policy, GZRS storage in prod, zone-redundant Container Apps, Front Door failover, IaC rebuild, RPO ≤ 5 min / RTO ≤ 1 hour targets | `PLAN.md` §6, `infra/bicep/main.bicep` |
| 🏗 **Infrastructure** | Container Apps (API), Foundry Agent Service (agents), VNet + private endpoints plan, API Management gateway, Bicep + azd, GitHub Actions CI with eval gate | `infra/bicep/`, `azure.yaml`, `.github/workflows/ci.yml` |

Design decisions with alternatives and tradeoffs: [docs/az-305-mapping.md](docs/az-305-mapping.md) and [docs/adr/](docs/adr/).

---

## 📁 Repository map

```
azure-ecosphere/
├── 🌍 README.md                    ← you are here
├── 📋 PLAN.md                      product plan, architecture, roadmap, launch plan
├── 📝 CHANGELOG.md                 release notes (current: 1.7.0)
├── 🚦 docs/release-checklist.md    release gates: local checks + cloud gates before production
├── 🛡 SECURITY.md                   vulnerability reporting + built-in protections
├── ☁ azure.yaml                    azd project (Bicep + Container Apps)
├── src/api/
│   ├── app/                        memory service, models, store adapters, audit, policy
│   │   ├── main.py                 FastAPI endpoints + console hosting
│   │   ├── service.py              remember · recall · forget · consolidate · sweep
│   │   ├── extraction.py           rule-based extractor: message → remember/forget intents
│   │   ├── harness.py              one turn: receive → extract → remember → recall → answer
│   │   ├── answer.py               answer seam: deterministic reply or Foundry model call
│   │   ├── mcp.py                  Model Context Protocol endpoint (tools for AI tools)
│   │   ├── telemetry.py            usage counters, limits, Prometheus metrics
│   ├── purge_job.py            scheduled purge job: calls POST /v1/admin/purge
│   │   ├── embeddings.py           deterministic local embedder + Foundry embeddings client
│   │   ├── knowledge.py            Azure AI Search retrieval client with citations
│   │   ├── evals.py                golden-set runner (shared by CLI and console)
│   │   ├── store.py                MemoryStore protocol + local InMemoryStore
│   │   ├── store_cosmos.py         Azure Cosmos DB adapter (managed identity)
│   │   └── console/                built React console served by the API (built by Vite, do not edit by hand)
│   ├── console-ui/                 React 19 + Vite source for the console: demo, memory, audit, evals
│   ├── tests/                      373 unit + API tests (+73 frontend tests in console-ui)
│   ├── Dockerfile                  container image for Azure Container Apps
│   └── requirements*.txt           runtime, dev, Azure extras
├── memory/
│   ├── schema/memory-item.schema.json
│   └── policies/retention.yaml     TTL, forget, consolidation, procedure review
├── evals/
│   ├── golden-set.jsonl            6 research-based scenarios
│   ├── thresholds.json             recall accuracy ≥ 0.9, stale violations = 0
│   └── run_evals.py                the eval gate (exits non-zero on regression)
├── agents/
│   ├── knowledge-agent/            Foundry knowledge agent: prompt, tools, memory contract,
│   │                               OpenAPI tool spec (ecosphere-tools.openapi.yaml)
│   └── ops-agent/                  procedural-memory demo agent
├── scripts/
│   ├── load_test.py                small load test: latency percentiles, errors, turns/sec
│   └── check_docs.py               checks Mermaid fences, local links, and SVG assets
├── infra/bicep/
│   ├── main.bicep                  orchestrates all modules
│   ├── modules/                    monitoring, identity, keyvault, storage, cosmos,
│   │                               foundry, search, api (Container Apps), rbac,
│   │                               network (optional), apim (optional), frontdoor (optional)
│   └── params/                     dev, stage, prod parameter files
├── infra/policy/
│   ├── baseline.bicep              subscription-scope policy definition + RG assignment
│   └── assignment.bicep            resource-group policy assignment module
├── infra/security/
│   └── defender.bicep              subscription-scope Defender for Cloud plans
├── docs/
│   ├── architecture.md             reference architecture + request flow
│   ├── architecture-roadmap.md     HLD + LLD of the prototype + six-phase plan with exit gates
│   ├── release-checklist.md        go/no-go release gates, rollout, rollback
│   ├── adoption-guide.md           founder, product team, and enterprise paths + checklist
│   ├── az-305-mapping.md           full domain mapping
│   ├── memory-design.md            memory model + research grounding
│   ├── mcp.md                      MCP endpoint setup for Claude Desktop, Cursor, VS Code
│   ├── foundry-agent.md            embeddings, Search knowledge index, Foundry agent + Copilot wiring
│   ├── enterprise-baseline.md      API Management gateway, policy baseline, Defender, purge job
│   ├── continuity.md               restore/failover runbook, load test, cost method
│   ├── network.md                  optional VNet, private DNS zones, private endpoints, VNet integration
│   ├── linkedin-launch.md          launch post, carousel, demo script (v2 plan in architecture-roadmap.md §6)
│   ├── adr/                        decision records (six: Bicep+azd, store, harness turn, model seam, governance, MCP)
│   └── assets/                     hero image, architecture/lifecycle diagrams, console screenshots
├── samples/
│   ├── agent_client.py             Python memory client + runnable demo
│   ├── typescript/ecosphere.ts     dependency-free TypeScript client
│   └── add-memory-in-10-lines.md   curl walkthrough
└── .github/workflows/
    ├── ci.yml                      tests, eval gate, YAML check, Bicep + params compile
    └── deploy.yml                  manual OIDC deploy of one environment (dev/stage/prod)
```

---

## 🗓 Project status and roadmap

| Phase | Scope | State |
| --- | --- | --- |
| **1 · Walking skeleton** | Memory API, console, tests, eval gate, Bicep, CI | ✅ **Done** (verified locally) |
| **2 · Memory depth (MVP)** | Four memory types, TTL, supersede, consolidation, forget flow, harness turn with step trace, audit trail API, eval gate in console + CI, agent demo with live flow diagram | ✅ **Done** (verified locally in a browser) |
| **2 · Azure depth** | Cosmos data-plane role, vector index policy, Foundry model answer seam, embedding deployment + `content_vector`, Search module + knowledge retrieval with citations, private network with the Container Apps VNet integration | 🟡 In repo: compiles (0 errors) and tested with fakes; a live deploy is not verified |
| **2 · Azure depth (rest)** | Foundry Agent Service registration (OpenAPI tool spec) and the Search index / document load | 🧭 Portal steps documented in [docs/foundry-agent.md](docs/foundry-agent.md); not verified live |
| **3 · Enterprise harness** | Usage counters, daily turn limit, item cap, data export, `/metrics`, prompt-injection guard, starter clients, adoption guide, MCP endpoint (`/mcp`) for AI tools | ✅ **Done** (verified locally) |
| **3 · Enterprise harness (rest)** | API Management AI gateway module, Azure Policy baseline, Defender for Cloud template, dev/stage/prod parameter files + deploy workflow, optional scheduled purge job | 🟡 In repo: compiles / tested; live deploy, the purge job run, and Defender plans not verified |
| **4 · Copilot + improvement loop** | Foundry agent wiring, Copilot Studio / Teams channel, Microsoft 365 Copilot plugin, Agent Optimizer loop | 🟡 Tool spec + human review endpoint + MCP knowledge/review tools done; portal wiring documented, not verified live |
| **5 · Continuity and scale** | Cosmos multi-region option, Front Door Standard failover option, failover drill, load test, cost per 1,000 conversations | 🟡 Template options and load test script written; the drill and cost are not measured |

The table above lists what is built in this repo today. The next steps — from a verified Azure deployment to a governance control plane, multi-region drills, SDKs, and an assurance pack — are planned phase by phase, with HLD, LLD, and exit gates, in **[docs/architecture-roadmap.md](docs/architecture-roadmap.md)**.

**Verified today:** 373 backend + 73 frontend tests pass (97% branch coverage) · memory eval gate 6/6 pass · planner eval gate 12/12 pass · Bicep compiles with 0 errors (main template, policy baseline, Defender template, dev/stage/prod parameter files) · OpenAPI tool spec is valid YAML · the local console shows the knowledge step and citations in a browser (with a stub Search client, since Azure Search is not configured locally) · `samples/agent_client.py` runs a 10-step demo against the live API · MCP tools work over HTTP (see tests and [docs/mcp.md](docs/mcp.md)).
**Not verified yet:** a live `azd up` against an Azure subscription (no Azure credentials in the build environment), live Foundry model, embedding, and Search calls (covered with fake transports only), Cosmos DB vector search against a live account (the query is checked with a fake container), API Management policy evaluation, the policy and Defender assignments, the Front Door failover, the optional purge job run, the Foundry agent and Copilot portal steps, a restore drill, and the cost per 1,000 conversations. The default answer is deterministic and the extractor is rule-based so anyone can run the full flow offline.

---

## ❓ FAQ

<details>
<summary><strong>Is this just RAG?</strong></summary>

No. **RAG** (retrieval-augmented generation) grounds answers in documents. **Memory** stores durable facts, preferences, procedures, and outcomes about a user or team across sessions, and governs them with TTL, supersede, forget, and audit. Ecosphere does both: Foundry IQ for knowledge (RAG), Ecosphere Memory API for user memory.
</details>

<details>
<summary><strong>Does it replace Microsoft Foundry, Azure OpenAI, or Copilot?</strong></summary>

No. It is a **harness and memory layer** that plugs into them. Foundry Agent Service runs the agent, Foundry models do the reasoning, Foundry IQ supplies knowledge, and Copilot Studio / Microsoft 365 Copilot are channels. Ecosphere supplies the memory lifecycle, governance, and deployable Azure stack around them.
</details>

<details>
<summary><strong>Do I need an Azure subscription to try it?</strong></summary>

No. Local mode (`ECOSPHERE_STORE=memory`) runs in memory with zero cost and zero cloud setup. You need Azure only for the cloud deployment and the Cosmos DB adapter.
</details>

<details>
<summary><strong>Is it multi-tenant?</strong></summary>

Yes. Tenant and user come from gateway headers, Cosmos DB is partitioned by `/tenant_id`, and tenant/user isolation is covered by tests.
</details>

<details>
<summary><strong>What stops the agent from storing secrets or personal data it should not?</strong></summary>

The API refuses credential-like content with `422` and writes an audit event. Retention is controlled by TTL policy. Users can forget one item, one key slot, or everything. Purview classification and stricter tenant policies are on the roadmap.
</details>

<details>
<summary><strong>Can I use it from Claude Desktop, Cursor, or VS Code?</strong></summary>

Yes. `POST /mcp` speaks the Model Context Protocol, so any MCP client can call `remember`, `recall`, `forget`, `list_memories`, `chat_turn`, `query_knowledge`, and `review_memory`. Add the URL and the two identity headers to your client config — see [docs/mcp.md](docs/mcp.md). The endpoint is tested over HTTP; a live run inside each client is not verified yet.
</details>

<details>
<summary><strong>Which models and frameworks does it work with?</strong></summary>

Any model in Microsoft Foundry (example: `gpt-4o-mini`), with model router for cost control. Because the memory API is plain HTTP, any agent framework (Microsoft Agent Framework, LangGraph, Semantic Kernel, custom code) can call it.
</details>

<details>
<summary><strong>Is it production-ready?</strong></summary>

It is a **reference harness**: the memory core is tested and the infrastructure compiles. Treat it as a strong starting point — add your compliance rules, run the tenant portal steps, and verify a live Azure deployment before production use.
</details>

<details>
<summary><strong>How is the console secured? Does it support Web3 wallets?</strong></summary>

The console loads only scripts and styles served by this API. There is no CDN and no inline script or style. FastAPI adds a strict `Content-Security-Policy` (`default-src 'self'`, `script-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, a tight `Permissions-Policy`, and `Cache-Control: no-cache` on the page. Identity never comes from the browser: the gateway injects `X-Ecosphere-Tenant` and `X-Ecosphere-User` from the validated Entra ID token. Wallet login (Web3) is not included. It adds no protection here and would add another login path to secure. Use Entra ID at the gateway.
</details>

<details>
<summary><strong>Why the name Ecosphere?</strong></summary>

An ecosphere is a complete, self-sustaining environment. Ecosphere is the complete environment for Azure AI agents: memory, knowledge, identity, governance, observability, and deployment — all inside your own cloud tenant. **Personalized** because memory makes every agent answer for this user, this team, this tenant.
</details>

---

## 🤝 Contributing and forking

**Fork it / use it as a template:**

1. Click **Fork** or **Use this template** on GitHub.
2. Run the local quick start and the eval gate.
3. Replace `contoso` / `u_482` sample identities and add your tenant policy.
4. Deploy to your Azure subscription with `azd up`.

**Contributing:**

- 🐛 Found a bug or a memory edge case? Open an issue with the scenario and expected behaviour.
- 🧪 Add a scenario to `evals/golden-set.jsonl` — new memory behaviours should come with an eval.
- 🔌 Building a Foundry Agent Service memory adapter or Copilot channel? Open a draft PR early.
- 📖 Design changes go in `docs/adr/` as a one-page decision record first.
- Run `cd src/api && pytest -q` and `python evals/run_evals.py` before you push. CI runs both, plus a Bicep compile.
- Change the console in `src/api/console-ui/`, then run `npm install && npm run build` there. Commit the rebuilt files in `src/api/app/console/`. The server does not need Node at runtime.
- Found a security problem? Report it privately — see [SECURITY.md](SECURITY.md).

---

## 🧰 Tech stack and keywords

**Stack:** Python 3.12 · FastAPI · Pydantic v2 · React 19 · Vite · Azure Container Apps · Azure Cosmos DB (NoSQL) · Microsoft Foundry · Foundry Agent Service · Foundry IQ (Azure AI Search) · Azure OpenAI · Microsoft Agent Framework · Model Context Protocol (MCP) · Microsoft Copilot Studio · Microsoft 365 Copilot · Microsoft Entra ID · Azure Key Vault · Azure API Management · Azure Front Door · Azure Monitor · Application Insights · Log Analytics · Azure Policy · Defender for Cloud · Microsoft Purview · Bicep · Azure Developer CLI (`azd`) · GitHub Actions · Docker

**Topics:** AI as a Service (AIaaS) · agent memory · long-term memory · procedural memory · AI agents · enterprise AI · Microsoft Foundry harness · Azure reference architecture · RAG · grounding · LLMOps · evaluation · guardrails · multi-tenant · serverless · AZ-305 · Azure Solutions Architect · memory-as-a-service · cloud harness · personalized AI

**Search terms this project answers:** *How do I add long-term memory to an Azure AI agent? · Microsoft Foundry Agent Service memory example · Azure AI-as-a-Service starter kit · enterprise AI agent harness on Azure · governed agent memory with Cosmos DB · procedural memory for LLM agents · AZ-305 hands-on project · Azure reference architecture with Bicep and azd · Copilot Studio agent with memory.*

---

## 📚 Research and references

The memory model is grounded in recent research and current Microsoft Foundry capabilities:

- **Microsoft Foundry Agent Service memory** — session, user-profile, and procedural memory; TTL; snapshots — [Microsoft Learn](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-memory), [Foundry blog](https://devblogs.microsoft.com/foundry/memory-build2026/)
- **Foundry IQ** (Azure AI Search knowledge bases with agentic retrieval and citations) — [Microsoft Learn](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq)
- **Memory in the Age of AI Agents** — unified survey of agent memory (arXiv 2512.13564) — [arXiv](https://arxiv.org/abs/2512.13564)
- **Long-Term Agent Memory through Complementary Curation and Consolidation** — hybrid episodic + relational memory, consolidation (AACL 2026) — [ACL Anthology](https://aclanthology.org/2026.findings-aacl.218.pdf)
- **ReMe: A Dynamic Procedural Memory Framework for Experience-Driven Agent Evolution** (ACL 2026) — [ACL Anthology](https://aclanthology.org/2026.findings-acl.829)
- **MemoryAgentBench** (ICLR 2026) and **MemoryArena** (PMLR 2026) — evaluating retrieval, test-time learning, forgetting, and multi-session action
- **Memora: From Recall to Forgetting** (ACL 2026) — stale-memory metric (FAMA) — [ACL Anthology](https://aclanthology.org/2026.findings-acl.1337)
- **Microsoft 365 Copilot extensibility** and **Copilot Studio** — [Microsoft Learn](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/overview)
- **Model Context Protocol** — tools for AI clients such as Claude Desktop and Cursor — [modelcontextprotocol.io](https://modelcontextprotocol.io/)
- **Product Hunt memory launches** — feature inputs for `POST /mcp` and the tool set: [OpenMemory MCP](https://www.producthunt.com/products/openmemory-mcp-2), [Mem0](https://www.producthunt.com/products/mem0-5), [Graphiti](https://www.producthunt.com/products/graphiti), [Byterover](https://www.producthunt.com/products/byterover). Field notes: [docs/mcp.md](docs/mcp.md).
- **AZ-305 study guide** — [Microsoft Learn](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305)

Full source list with URLs: [PLAN.md](PLAN.md) §18.

---

## 📄 License

[MIT](LICENSE) © 2026 Ecosphere contributors. Copy it, fork it, deploy it, build a company on it. Attribution is appreciated.

<div align="center">
<sub>Built as an AZ-305 portfolio project — and as a harness teams can actually ship. ⭐ Star it if it helps you.</sub>
</div>
