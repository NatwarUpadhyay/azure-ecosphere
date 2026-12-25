# Ecosphere — Product and Build Plan

Status: draft v0.1
Date: 25 December 2026
Owner: Azure Solutions Architect candidate
Goal: One repo that (1) demonstrates AZ-305 design skill, (2) shows modern Azure AI
Foundry, Copilot, and memory design, and (3) companies can copy into their own Azure
environment.

---

## 0. Short version

**Product:** Ecosphere — a governed memory and agent harness for Microsoft Foundry. It is
sold as AI-as-a-Service and also shipped as a copy-and-deploy repo.

**One-line hook:** *"Your agents forget. Your customers do not. Ecosphere gives enterprise
AI a governed memory — on Azure."*

**What it does in one sentence:** Companies add one line to their agent code and Ecosphere
gives the agent short-term, long-term, and procedural memory, permission-aware
knowledge from Foundry IQ, evaluation, tracing, and cost controls — all inside their own
Azure tenant.

**Why this wins for the exam and LinkedIn:**
- It touches all four AZ-305 domains with real design decisions (identity, data,
  continuity, infrastructure), not just a chat demo.
- Memory is the current research frontier. Ecosphere turns 2025–2026 papers and Foundry
  memory features into working architecture.
- "Copy my repo into your Azure" is a credible enterprise harness, not a toy.

---

## 1. Name and positioning

### Pick

| Item | Value |
| --- | --- |
| Product name | **Ecosphere** (repo: `azure-ecosphere`) |
| Descriptor | **Personalized Cloud Harness for Azure AI** |
| Tagline | *Agents remember. Enterprises scale.* |
| Category label | AI as a Service (AIaaS) |
| Domain target | ecosphere.dev / azure-ecosphere.dev (check before purchase) |

Name check: the repo was first created as `mnemo` (a working name), then renamed to
`azure-ecosphere`. The earlier name came from Mnemosyne, the Greek goddess of memory.
**Ecosphere** is chosen now because it names the whole product (a full environment for
Azure AI), not only memory, and the words "Azure" and "cloud harness" help founders and
platform engineers find the repo in search.

### Why founders and top developers search for this name

Founders and platform engineers search GitHub for: `azure ai agents`, `agent memory`,
`microsoft foundry harness`, `ai as a service azure`, `cloud harness`.
The repo name, description, and topics cover all of them:
- Name: `azure-ecosphere` (contains "azure")
- Description: "the Personalized Cloud Harness for Azure AI"
- Topics: `azure`, `microsoft-foundry`, `ai-agents`, `agent-memory`, `ai-as-a-service`,
  `cloud-harness`, `az-305`, `copilot`, `azure-openai`, `solution-architect`

### Why "Cloud Harness" and "Personalized"

- **Harness:** companies copy it and run it in their own tenant. It is the frame that holds
  models, memory, knowledge, identity, and controls together. A harness is what a team
  plugs an agent into, not another framework it must learn.
- **Personalized:** memory makes every agent answer for this user, this team, this tenant.
  The personalization is the value founders and product teams buy.

### Why "AI as a Service" is the better hook than "SaaS"

- AIaaS names the capability companies buy (memory, grounding, agents), not just software.
- It frames Ecosphere as a layer they plug into, which matches the "copy the repo" harness.
- It fits the buyer: platform teams that must scale AI across many projects.

### Name alternatives (if Ecosphere is taken)

| Name | Hook | Notes |
| --- | --- | --- |
| MemGrid | "Memory grid for every agent" | Clear, technical; narrow (memory only) |
| RecallForge | "Forge recall into production" | Strong verb, close to Microsoft Recall branding — check |
| CogniCitadel | "Citadel-grade memory" | Ties to Azure Citadel reference architecture |
| LoomStack | "Weave memory into every agent" | Friendly, less literal |

Action: check handles, trademark, and NuGet/PyPI names before publishing.

### Positioning statement

> For founders and platform teams running AI agents on Azure, Ecosphere is the
> personalized cloud harness that makes agents reliable across sessions, teams, and
> tools. Unlike raw retrieval or a bare SDK, Ecosphere combines Foundry Agent Service
> memory, Foundry IQ knowledge, evaluation, and enterprise controls in one deployable
> layer, in your own Azure tenant.

---

## 2. Problem

1. **Agents have amnesia.** Every new session starts from zero. Users repeat themselves.
2. **Chat history is not memory.** A session stores messages. It does not extract durable
   facts, preferences, or how-to procedures.
3. **Memory without governance is a liability.** Stale facts, private data, and wrong
   memories get reused. Regulators and security teams need retention, deletion, and
   audit.
4. **Enterprises rebuild the same harness.** Identity, gateways, tracing, evaluation,
   cost controls, and network isolation are rebuilt per project.
5. **Most demos stop at "it answers".** They skip evaluation, failure recovery,
   multi-region design, and cost.

Ecosphere answers all five with one layer and one repo.

---

## 3. Product: three surfaces

| Surface | For | What it is |
| --- | --- | --- |
| **Ecosphere Memory** (AIaaS API) | App and agent developers | Managed memory API: remember, recall, forget, consolidate. Wraps Foundry Agent Service memory stores and adds governance. |
| **Ecosphere Harness** (repo) | Platform teams | A deployable Azure reference implementation. Copy, run `azd up`, get the full stack in your tenant. |
| **Ecosphere Console** (web app) | Architects, ops, and reviewers | A dashboard that shows memory, traces, evaluations, costs, and policy status. This is the LinkedIn demo. |

### Value pillars

1. **Remember** — session, user-profile, and procedural memory.
2. **Ground** — Foundry IQ knowledge bases with permission-aware retrieval.
3. **Govern** — Entra ID, RBAC, TTL, forget, audit, private networking.
4. **Improve** — evaluation, Agent Optimizer loop, procedural memory learning.
5. **Control** — model routing, quotas, budgets, and cost visibility.

---

## 4. Reference architecture

See [docs/architecture.md](docs/architecture.md) for diagrams. Summary of layers:

| Layer | Azure services | Job |
| --- | --- | --- |
| Experience | Static Web Apps, Teams / M365 Copilot, Copilot Studio | Chat, console, and channel |
| Edge and API | Azure API Management (AI Gateway), Front Door, WAF | Auth, rate limit, token limit, routing |
| Agent runtime | Microsoft Foundry, Foundry Agent Service, Microsoft Agent Framework | Prompt and hosted agents, toolboxes, MCP |
| Models | Foundry Models, model router, Azure OpenAI | Model choice and routing |
| Memory | Foundry Agent Service memory stores + Azure Cosmos DB + Azure AI Search (Foundry IQ) | Session, profile, procedural, episodic memory |
| Knowledge | Foundry IQ, Azure AI Search, Blob / Data Lake, SharePoint | Permission-aware grounding |
| Integration | Azure Functions, Logic Apps, Service Bus, Event Grid, MCP tools | Actions and async work |
| Identity and secrets | Microsoft Entra ID, managed identities, Key Vault | No secrets in code |
| Observability | Application Insights, Azure Monitor, Log Analytics, Foundry tracing and evaluations | Traces, metrics, eval scores |
| Governance | Azure Policy, Defender for Cloud, Purview, Cost Management, AI Gateway | Compliance, security, FinOps |
| Network | VNet, private endpoints, Private Link, egress control | Isolated traffic |
| Continuity | Cosmos DB multi-region, Storage RA-GRS, zone redundancy, backups | RTO/RPO targets |

### Core request flow

1. User sends a message from the console, Teams, or an app.
2. API Management checks the token, applies quotas, and forwards to the agent.
3. Foundry Agent Service loads the agent definition (model, instructions, tools).
4. Ecosphere retrieves memory: user profile, relevant session facts, relevant procedures.
5. Foundry IQ retrieves permitted knowledge with citations.
6. The model answers; tools run only through allowed, audited endpoints.
7. Ecosphere writes back: new facts go to the memory store, session state is kept.
8. Traces go to Application Insights. Evaluations score the turn.
9. Procedural memory is extracted from successful runs and reviewed before reuse.

---

## 5. Memory design grounded in research

Full detail in [docs/memory-design.md](docs/memory-design.md). The design uses four
memory types and maps each to a paper or product feature.

| Memory type | What it stores | Lifetime | Source |
| --- | --- | --- | --- |
| Session memory | Current conversation state | One thread | Foundry Agent Service session memory; MemoryAgentBench |
| User profile memory | Durable preferences and facts | Weeks to months, TTL | Foundry Agent Service user memory; Memora benchmark |
| Procedural memory | How-to steps that worked before | Learned, versioned | Foundry procedural memory (Build 2026); ReMe (ACL 2026) |
| Episodic memory | Events, decisions, outcomes across tasks | Configurable, consolidated | Hybrid episodic + relational memory (AACL 2026); MemoryArena |

### Research takeaways that shape the build

1. **Memory is a first-class primitive.** The 2025 survey *Memory in the Age of AI Agents*
   separates memory into token, parametric, and latent forms, and factual, experiential,
   and working functions. Ecosphere implements token-level factual (user profile) and
   experiential (procedural, episodic) memory.
2. **Hybrid memory beats a single store.** Episodic memory plus structured relational
   memory reaches 90.2% on LoCoMo and 85.5% on LongMemEval-S, and consolidation shrinks
   the store by about 16% with little accuracy loss. Design: Cosmos DB holds structured
   profiles and relations; the memory store and search index hold episodic content.
3. **Procedures must be refined, not appended.** ReMe (ACL 2026) shows utility-based
   refinement beats passive accumulation. Design: each procedure has a success count, a
   last-verified date, and a review status.
4. **Test remembering, forgetting, and acting.** MemoryAgentBench (ICLR 2026) covers
   accurate retrieval, test-time learning, long-range understanding, and selective
   forgetting. MemoryArena (PMLR 2026) shows strong recall scores can hide weak
   multi-session action. Design: Ecosphere's golden set includes a forget test and a
   multi-session task test, not only simple recall.
5. **Forgetting matters.** Memora (ACL 2026) adds FAMA, a metric that penalizes use of
   obsolete memory. Design: TTL, supersede rules, and a "stale memory" evaluation metric.
6. **Active retrieval control helps.** AutoMEM (AACL 2026) finds agent-controlled
   retrieval beats a single fixed route. Design: expose both semantic search and an
   explicit, audited lookup for the agent.
7. **Memory is only as good as the loop.** The Microsoft Foundry Agent Optimizer closes
   the cycle: evaluate, generate candidates, rank, deploy. Design: Ecosphere ships an
   evaluation gate in the pipeline.

---

## 6. Azure service map to AZ-305 domains

Exam weights (official, 2026): Identity, governance, monitoring 25–30%; data storage
20–25%; business continuity 15–20%; infrastructure 30–35%.
Full tables in [docs/az-305-mapping.md](docs/az-305-mapping.md).

### Domain 1 — Identity, governance, and monitoring (25–30%)

| Need | Ecosphere design | Services |
| --- | --- | --- |
| Users sign in | Entra ID, MFA, Conditional Access | Microsoft Entra ID |
| Service to service without secrets | Managed identity for every component | Managed identities |
| Secrets and keys | Central vault, no keys in code | Key Vault |
| Badge access | Just-in-time admin, approval | Privileged Identity Management |
| Resource access | Least privilege roles per resource | Azure RBAC |
| Guardrails | Policy for allowed regions, SKUs, public access, tags | Azure Policy, management groups |
| Logs and traces | One workspace, diagnostic settings, OpenTelemetry | Azure Monitor, Log Analytics, Application Insights |
| Security posture | Defender for Cloud, Defender for AI | Microsoft Defender for Cloud |
| Data governance | Scan, classify, label | Microsoft Purview |

### Domain 2 — Data storage (20–25%)

| Need | Ecosphere design | Services |
| --- | --- | --- |
| Structured memory and user profiles | Global, low-latency, multi-region writes | Azure Cosmos DB (NoSQL) |
| Unstructured docs and traces | Blob storage with hot/cool/archive tiers | Azure Blob Storage, Data Lake Storage Gen2 |
| Knowledge search | Hybrid retrieval with permissions | Foundry IQ (Azure AI Search) |
| Cache and sessions | Low-latency session cache | Azure Managed Redis (optional) |
| Operational data | Small relational store for tenants and billing | Azure SQL Database (serverless) |
| Data movement | Pipelines for ingestion of knowledge | Azure Data Factory (optional) |

### Domain 3 — Business continuity (15–20%)

| Need | Ecosphere design | Services |
| --- | --- | --- |
| Memory survives region loss | Cosmos DB multi-region writes, backup policy | Cosmos DB, Azure Backup |
| Storage survives region loss | Geo-redundant storage | Blob Storage (RA-GRS / GZRS) |
| Compute recovery | Zone-redundant App Service or AKS, paired region | App Service / AKS, Front Door |
| Config recovery | Infrastructure as code, Key Vault backup | Bicep / Terraform, Key Vault |
| Targets | RPO ≤ 5 min, RTO ≤ 1 hour for the memory API | Tested with a failover runbook |
| Agent state | Foundry memory snapshots, external state for idle sessions | Foundry Agent Service |

### Domain 4 — Infrastructure (30–35%)

| Need | Ecosphere design | Services |
| --- | --- | --- |
| Host the console and API | Container Apps or App Service, zone redundant | Azure Container Apps, App Service |
| Async jobs (consolidation, evals) | Queue-triggered functions and workers | Azure Functions, Service Bus |
| Network isolation | VNet, subnets, private endpoints, no public data path | VNet, Private Link, Private Endpoints |
| Traffic entry | WAF, TLS, global routing | Front Door, API Management |
| Predictable capacity | Optional GPU or CPU pool for hosted agents | AKS (optional) |
| Deploy | One command, repeatable environments | Azure Developer CLI (`azd`), Bicep |
| CI/CD | Build, test, eval gate, deploy | GitHub Actions |

---

## 7. Copilot and Foundry AI services integration

| Capability | How Ecosphere uses it |
| --- | --- |
| Foundry Agent Service | Hosts prompt and hosted agents; provides memory stores, toolboxes, MCP, voice, and session isolation |
| Foundry memory (user, session, procedural) | Core memory engine. Ecosphere adds governance, TTL policy, consolidation, and review |
| Foundry IQ (Azure AI Search) | Permission-aware knowledge bases and agentic retrieval with citations |
| Foundry Models and model router | Picks the cheapest model that meets the quality bar per task |
| Microsoft Agent Framework | Code-first orchestration for multi-agent flows; open standard |
| Foundry evaluations and Agent Optimizer | Quality gate in CI and a self-improving loop for prompts and procedures |
| Foundry governance | Inventory, cost views, policy status, AI Gateway controls |
| Microsoft IQ (Work IQ, Foundry IQ, Fabric IQ) | Optional context from Microsoft 365 and business data |
| Copilot Studio | Publish selected agents to Teams and other channels; makers can attach a Foundry IQ knowledge base |
| Microsoft 365 Copilot extensibility | Package Ecosphere skills as a plugin or declare an agent, so it runs inside Copilot |
| Copilot Tuning (Frontier Tuning) | Optional: tune behavior with expert samples and evaluation criteria |
| Microsoft 365 Copilot | The end-user surface for "remember this" and "forget this" commands |

Positioning line for LinkedIn: *"Ecosphere is the memory harness that plugs into Foundry
Agent Service and Copilot, not a replacement for them."*

---

## 8. Security, governance, and compliance

- **Identity:** Entra ID for users. Managed identity for every service. No connection
  strings in code.
- **Secrets:** Key Vault with RBAC and purge protection.
- **Network:** Private endpoints for Foundry, Cosmos DB, Storage, Search, Key Vault, and
  the database. Egress rules on agents. No public data path.
- **Data:** Customer data stays in the tenant. Memory stores are partitioned per tenant
  and per user. Encryption with customer-managed keys where required.
- **Memory privacy:** "Forget me" deletes memory items and triggers a review. TTL limits
  retention. No secrets or regulated identifiers stored unless allowed by policy.
- **Content safety:** Prompt shields and groundedness checks on model input and output.
- **Audit:** Every memory read, write, and delete is logged. Evaluation runs are kept as
  evidence.
- **Governance:** Azure Policy for allowed regions and SKUs; Purview classification on
  knowledge sources; Defender for Cloud for posture; AI Gateway policies for token limits.

---

## 9. Reliability, scale, and performance

- **Scale:** Stateless API and console behind Front Door. Memory API scales horizontally.
  Cosmos DB partitions by tenant and user.
- **Resilience:** Health probes, retries with backoff, circuit breaker on model calls,
  queue-based work for consolidation and evaluation.
- **Idle cost:** Hosted agents scale to zero; memory snapshots cut cold-start time.
- **Targets (first version):** 99.9% API availability, p95 response under 3 seconds
  excluding model time, RPO 5 minutes, RTO 1 hour.
- **Load test:** k6 or Azure Load Testing against the memory API and the chat endpoint.

---

## 10. Cost model and FinOps

| Cost driver | Control |
| --- | --- |
| Model tokens | Model router, per-tenant token limits in APIM, prompt and context trimming |
| Memory extraction | Batch extraction, TTL, consolidation to shrink the store |
| Cosmos DB | Serverless or autoscale; partition design |
| Search | Right-size tier; serverless or usage-based where available |
| LLM calls in evaluation | Run evals on a sample and on change, not on every turn |
| Observability | Sampling in Application Insights, retention settings |

Add: budgets and alerts in Cost Management, cost tags per tenant, and a FinOps view in
the console. Show estimated cost per 1,000 conversations in the README.

---

## 11. Observability and continuous improvement loop

```
turn -> trace -> evaluate -> find weak spots -> change prompt/procedure -> re-evaluate -> deploy
```

- OpenTelemetry traces from API and agents to Application Insights.
- Foundry tracing for agent steps, tool calls, and token use.
- Golden set of questions and scenarios in the repo: recall, forbidden recall,
  multi-session task, grounded answer, refusal.
- Evaluators: groundedness, relevance, coherence, memory accuracy, stale-memory penalty.
- CI gate: block deploy when scores drop below thresholds.
- Weekly: Agent Optimizer proposes prompt and procedure changes; a human approves.

---

## 12. Repo layout (the harness companies copy)

```
ecosphere/
  README.md                  # quick start, architecture, cost, screenshots
  PLAN.md                    # this plan
  azure.yaml                 # azd project
  infra/
    bicep/                   # modules per service, env params for dev/stage/prod
      main.bicep
      modules/
        foundry.bicep
        agent-service.bicep
        memory-cosmos.bicep
        search-iq.bicep
        storage.bicep
        keyvault.bicep
        apim.bicep
        monitoring.bicep
        network.bicep
        policy.bicep
  src/
    api/                     # memory API (HTTP)
    console/                 # web console
    worker/                  # consolidation and evaluation jobs
    shared/                  # contracts and clients
  agents/
    knowledge-agent/         # prompt agent, grounded in Foundry IQ
    ops-agent/               # procedural memory demo
  memory/
    schema/                  # memory item schema, TTL policy
    policies/                # retention, supersede, forget rules
  evals/
    golden-set.jsonl
    evaluators.py
    thresholds.yaml
  pipelines/
    ci.yml                   # build, unit tests, eval gate
    deploy.yml               # azd deploy per environment
  docs/
    architecture.md
    az-305-mapping.md
    memory-design.md
    adr/                     # one page per design decision
    runbooks/                # failover, restore, incident
  samples/
    add-memory-in-10-lines.md
```

The README must let a team go from clone to a running stack in under 30 minutes.

---

## 13. SaaS packaging and pricing (hypothesis, validate later)

| Tier | Who | What | Price idea |
| --- | --- | --- | --- |
| **Open Harness** | Any Azure team | Repo, Bicep, samples | Free, license with attribution |
| **Team** | One department | Hosted memory API, console, SSO, 10 agents | Per active user and per memory write |
| **Enterprise** | Regulated company | Private deployment in their tenant, custom retention, audit exports, DR runbook support | Annual contract |

Revenue logic: price on value (memory and reliability), not on tokens. Azure usage is
billed to the customer's subscription, so Ecosphere does not sit between the customer and
Microsoft.

---

## 14. Delivery roadmap

### Phase 0 — Foundation (this plan)
- Folder, plan, diagrams, name check. Done when the plan is shared.

### Phase 1 — Walking skeleton (first demo)
- `azd up` deploys Foundry, Agent Service, Cosmos DB, Key Vault, monitoring.
- One knowledge agent grounded in Foundry IQ.
- Memory API with remember, recall, forget.
- Console shows a chat and memory list.
- Done when a new session recalls a fact from an old session.

### Phase 2 — Memory depth and research tie-in
- User profile, procedural, and episodic memory.
- TTL, supersede, consolidation worker, "forget me" flow.
- Golden set with recall, forget, stale-memory, and multi-session tests.
- Done when evaluation scores are in CI and the stale-memory metric passes.

### Phase 3 — Enterprise harness
- APIM AI gateway, private endpoints, managed identities, Key Vault references.
- Azure Policy and Defender for Cloud baseline.
- CI/CD with eval gate, multi-environment Bicep.
- Done when the repo deploys to a second subscription with no manual steps.

### Phase 4 — Copilot surface and improvement loop
- Publish the knowledge agent to Teams via Copilot Studio; package a Copilot plugin.
- Agent Optimizer loop with human approval; model router for cost.
- Done when a team member uses the agent in Teams and a procedure improves from a run.

### Phase 5 — Continuity and scale proof
- Cosmos DB multi-region, storage geo-redundancy, Front Door failover.
- Load test report and failover runbook.
- Cost per 1,000 conversations measured.
- Done when a failover drill passes the RTO target and numbers are in the README.

### Phase 6 — Launch
- README, architecture diagrams, 3-minute demo video, LinkedIn post, ADR set.
- Done when the post is live and the repo is public.

---

## 15. Demo scenarios (the proof for LinkedIn)

1. **Recall:** User says "I prefer short answers and EUR currency." Next session, a new
   thread answers in short form with EUR. Memory list shows the stored profile.
2. **Forget:** User says "Forget my currency preference." Later answers stop using EUR.
   Audit log shows the delete.
3. **Grounding:** Agent answers a policy question with citations from Foundry IQ, and
   refuses when no source exists.
4. **Procedural memory:** A three-step ops task is done once; on a later run the agent
   follows the saved steps and skips a known failed step.
5. **Governance:** Console shows managed identity, private endpoints, policy compliance,
   and cost for the tenant.
6. **Continuity:** Failover runbook and test results. (Show in the README; do not fake a
   live region failure.)

---

## 16. LinkedIn launch plan

Full draft copy and assets in [docs/linkedin-launch.md](docs/linkedin-launch.md).

- **Format:** 1 short video (3 min) + 1 carousel (8 slides) + 1 repo link + 1 post.
- **Structure of the post:**
  1. Hook: "Most Azure AI demos forget who they are talking to."
  2. The problem in 2 lines.
  3. What I built: Ecosphere, one paragraph.
  4. 4 proof points: research-backed memory, Foundry + Copilot, AZ-305 design, deployable repo.
  5. Architecture image.
  6. Ask: "Copy the repo, run `azd up`, tell me what you would add."
- **Hashtags:** #Azure #MicrosoftFoundry #AZ305 #AIaaS #SolutionArchitect #AgenticAI
- **Engagement:** reply to comments with the specific design decisions (identity,
  continuity, memory TTL), not just "thanks".

---

## 17. Success metrics, risks, and open decisions

### Metrics
- Deploy time from clone: under 30 minutes.
- Memory recall accuracy and stale-memory rate on the golden set.
- Eval gate pass rate in CI.
- Cost per 1,000 conversations.
- README conversion: repo visitors to stars and forks.

### Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Foundry preview features change | Pin SDK versions, wrap features behind an interface, keep ADRs |
| Azure costs grow during demos | Budgets, TTL, small SKUs, scale to zero, clean-up script |
| Memory stores private data | TTL, forget flow, classification with Purview, policy |
| Demo looks like a toy | Show governance, evals, failover, and cost numbers, not only chat |
| Name conflict | Check handles before launch; have a backup name |
| Over-scoping the build | Ship Phase 1 first; each phase is a demo |

### Open decisions
1. Bicep or Terraform as primary IaC. (Recommend Bicep for Azure-native simplicity.)
2. One Foundry resource with many projects, or one per workload. (Recommend one resource
   for the demo, document the enterprise split.)
3. Cosmos DB serverless vs autoscale for the first version.
4. Single region with geo-redundant storage for Phase 1; multi-region in Phase 5.
5. Console framework. (Recommend a simple web app; the console is a demo surface.)

---

## 18. References

- Microsoft Learn — Exam AZ-305 study guide: https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305
- Microsoft Foundry — Agent Service: https://azure.microsoft.com/en-us/products/ai-foundry/agent-service
- Microsoft Learn — Memory in Foundry Agent Service: https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-memory
- Microsoft Foundry Blog — Memory at Build 2026: https://devblogs.microsoft.com/foundry/memory-build2026/
- Microsoft Foundry Blog — Agent Service at Ignite 2026: https://devblogs.microsoft.com/foundry/whats-new-in-foundry-agent-service-at-ignite-2026/
- Microsoft Learn — Foundry architecture: https://learn.microsoft.com/en-us/azure/foundry/concepts/architecture
- Microsoft Learn — Foundry IQ: https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq
- Microsoft Learn — Microsoft 365 Copilot extensibility: https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/overview
- Microsoft Learn — Copilot Tuning overview: https://learn.microsoft.com/en-us/microsoft-365/copilot/copilot-tuning-overview
- Azure Cosmos DB Blog — Powering memory in Foundry Agent Service: https://devblogs.microsoft.com/cosmosdb/powering-memory-in-foundry-agent-service-with-azure-cosmos-db
- arXiv 2512.13564 — Memory in the Age of AI Agents: https://arxiv.org/abs/2512.13564
- AACL 2026 — Long-Term Agent Memory through Complementary Curation and Consolidation: https://aclanthology.org/2026.findings-aacl.218.pdf
- ACL 2026 — ReMe: A Dynamic Procedural Memory Framework: https://aclanthology.org/2026.findings-acl.829
- ICLR 2026 — MemoryAgentBench: https://proceedings.iclr.cc/paper_files/paper/2026/file/fd1eff9dd295df50a41f2521942fa31d-Paper-Conference.pdf
- PMLR 2026 — MemoryArena: https://proceedings.mlr.press/v306/he26am.html
- ACL 2026 — Memora: From Recall to Forgetting: https://aclanthology.org/2026.findings-acl.1337
- AACL 2026 — AutoMEM cross-scenario memory: https://aclanthology.org/2026.aacl-long.211.pdf
