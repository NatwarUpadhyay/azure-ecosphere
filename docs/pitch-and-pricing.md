# Pitch, customers, and pricing — how Ecosphere goes to market

This is the business page behind the website sections **Pitch**, **Customers**,
**Pricing**, **Agent loop**, and **For students**. It gives a founder or a
student one place with the narrative, the buyer list, the proposed price
ladder, and the honest gaps.

**Status:** proposed pricing and a pitch draft. There are **zero paying
customers** today. Every price below is a 2026 modeling assumption, not a
validated market price and not a quote. Azure consumption is extra and is paid
to Microsoft from the customer's own subscription.

## 1. The pitch in 60 seconds

**One line:** Ecosphere is the governed memory and trust layer for Azure AI
agents. Agents remember each user across sessions, refuse secrets, prove
quality with evals, and pass an audit inside the customer's own Azure tenant.

| Part | What to say |
| --- | --- |
| Problem | Agents forget users, leak secrets, and cannot prove what they did. Every team rebuilds memory, guardrails, evals, and audit before an enterprise pilot passes review. |
| Why now | Every company is shipping agents. Security teams now treat memory writes as privileged. Cloud vendors ship plan-and-approve agents by default. The missing layer is governed memory with proof. |
| Wedge | Start with Azure teams on Microsoft Foundry. Ship the smallest complete stack: memory, context budget, eval gates, hash-chained audit, MCP, and Bicep inside the tenant. |
| Product | Local demo in two minutes, 7 console tabs, 8 MCP tools, bounded six-agent team, 50 VC critics, 100+ runnable founder features. |
| Business model | Open core. Free MIT core; revenue from paid pilots, Team plans, and Enterprise controls and support. |
| Traction (honest) | Zero paying customers today. A public repo, a full local test suite (backend + frontend), two eval gates, 50 VC critics, 50 runnable founder features, and a dated release checklist. |
| Ask | Three design partners for a 30-day paid pilot, security-review feedback, and a pre-seed round to record live Azure gates and land ten pilots. |

### What not to say on a slide

- Do not claim live Azure deployment, measured cost per 1,000 turns, an
  uptime SLA that was measured, certifications, or customers. None of those
  are verified.
- Do not call the 50 VC critics real investor feedback. They are deterministic
  personas written for the repo.
- Do not present ROI or pricing math as measured customer results. They are
  formulas with inputs on the page.

## 2. Who pays, and for what

| Segment | Buyer | Pain today | What they buy | Why they pay |
| --- | --- | --- | --- | --- |
| AI-native startups (seed to Series B) building on Azure or Foundry | CTO, VP Engineering | The demo works, but enterprise deals stall on memory, audit, and cost questions | Governed memory, eval gates, audit evidence, cost model, paid pilot | Reaches enterprise-ready faster than building the glue in-house |
| Regulated enterprises: finance, health, insurance, public sector | CISO, compliance lead, platform team | Agents cannot hold customer facts outside their control; no proof of who read or changed what | Private network, secret refusal, hash-chained audit, export and erase, retention, approval gate | Shorter security review, lower incident risk, audit evidence on demand |
| System integrators and consultancies | Delivery lead, solution architect | Every client needs the same memory and audit layer rebuilt by hand | Repeatable stack, planner, pilot kit, 50 founder features | More pilots per consultant; reusable delivery asset |
| Students, career switchers, open-source builders | Student, professor, hackathon team | Tutorials stop at a chat app; employers ask about the full agent loop, evals, audit, and deployment | Free MIT core, local mode, docs, test suite, fork guide | Free learning and portfolio proof; top of the hiring funnel |

### First ten design partners (target profile)

1. Azure shop with an internal support, HR, IT helpdesk, or knowledge agent
   already in pilot.
2. 200 to 2,500 employees, or a product team with 50+ business users.
3. A security or compliance reviewer who will read the review pack.
4. One measurable success metric for 30 days: verified recall accuracy, audit
   chain valid, cost per 1,000 turns, or staff minutes saved.

## 3. Proposed pricing (2026 list, not yet validated)

| Plan | Price | Unit | Best for | What is included |
| --- | --- | --- | --- | --- |
| Community | $0 | forever, MIT | Students, founders, prototypes, forks | Full open-source core, 7 console tabs, 8 MCP tools, 50 VC critics, 100+ founder features, local mode, tests and evals |
| Paid pilot | $5,000 | fixed fee, 30 days | Teams starting on Azure | One tenant, up to 200 users, one use case, deployment help, security review pack, 30-day success readout, full credit toward an annual plan |
| Team | $1,500 | per month, up to 500 users | Product teams shipping agents | Managed controls plane (roadmap), SSO and gateway identity, audit exports, eval trend reports, priority fixes, email support; add-on governed turns $8 per 1,000 over 100k included |
| Enterprise | $40,000+ | per year, from 1,500 users | Regulated teams | Private network, customer-managed keys, custom retention and purge, WORM or Confidential Ledger audit anchor (roadmap), gateway JWT, security review support, named support, target 99.9% SLA, annual true-up |

### Why these numbers

- **Pilot is a product, not free consulting.** A fixed $5,000, 30-day fee
  covers a focused tenant and one metric. It converts to credit if the team
  continues, so the buyer risks time, not a second budget cycle.
- **Team plan anchor.** 200 users at $1,500/month = $18,000 annual contract
  value. The modeled Azure token cost stays an assumption until a live cost
  window is recorded, so margin is not claimed.
- **Enterprise floor.** $40,000/year matches the paperwork and support load of
  a security review, private networking, and audit evidence. Multi-year
  discounts are a negotiation lever, not a list price.
- **Usage add-on.** $8 per 1,000 governed turns over the included 100k is a
  starting point; replace it with real cost data from the first live Azure
  cost window.
- **Open core stays free.** The MIT core is the distribution engine and the
  student funnel. Paid value is the controls plane, deployment help, support,
  and enterprise guarantees.

### Price tests for the first three pilots

1. Ask each design partner for a budget range before showing the list price.
2. Offer the $5,000 pilot first; do not discount the pilot fee, extend scope
   only with a signed change.
3. At day 30, convert to Team or Enterprise with a written success readout.
4. Track: pilot-to-paid conversion, time to first governed turn, cost per
   1,000 turns, net revenue retention, payback per client.

## 4. Agent loop vocabulary (what is shipped vs planned)

The website shows a **7-step bounded harness loop** per message:

1. Receive the message (REST, MCP, console).
2. Policy check: refuse secrets and injection.
3. Extract memory intents with rules, or an optional model.
4. Remember or supersede in typed memory with TTL.
5. Recall with keyword, entity, confidence, recency, and vector signals.
6. Build a context packet under a token budget with drops and a hash.
7. Return an answer with a trace; every step joins one hash-chained audit.

A second shipped loop is the **multi-agent handoff loop**: policy, router,
memory, context, planner, and synthesizer, hop cap 5, per-hop checkpoints,
tool allow-lists, one audit event.

A general **tool-calling loop** with step limits is roadmap item R14 and is
**not shipped**. Say "planned" when you talk about it.

## 5. For students: fork guide and ATS keywords

The repo is built to be read, forked, and explained. Use it for a portfolio,
class project, hackathon, or interview story. Claim only what you can run and
explain.

### Fork in three steps

```bash
git clone https://github.com/NatwarUpadhyay/azure-ecosphere.git
cd azure-ecosphere && make demo
```

1. Run the local demo. No Azure account and no model key are needed.
2. Read `docs/release-checklist.md`, `docs/features.md`, `evals/`, and the
   ADRs. Every claim points to a test, an eval, or a file.
3. Change something real: add a critic in `src/api/app/vc_swarm.py`, add a
   feature in `src/api/app/founder_os.py`, change a pricing tier in
   `src/api/console-ui/src/components/PitchSections.jsx`, and open a pull
   request.

### Keywords that are true in this repo

An applicant tracking system (ATS) scans resumes and profiles for role keywords.
These map to real code here:

| Keyword | Where it lives |
| --- | --- |
| Agentic AI, AI agents, agent loop | `src/api/app/harness.py`, `docs/multi-agent.md` |
| Tool calling, Model Context Protocol (MCP) | `src/api/app/mcp.py`, `GET /mcp`, `integrations/mcp/` |
| Multi-agent orchestration, handoffs, checkpoints | `src/api/app/orchestrator.py`, `checkpoints.py` |
| Memory lifecycle, supersede, TTL, retention | `src/api/app/service.py`, `policies.py` |
| Retrieval-augmented generation (RAG) | `src/api/app/knowledge.py`, `evals/` |
| Context engineering, token budget | `src/api/app/context_packet.py` |
| Guardrails, injection refusal, quotas | `src/api/app/service.py`, `planner.py`, `telemetry.py` |
| LLM evals, golden set, CI gate | `evals/`, `src/api/app/evals.py`, `.github/workflows/ci.yml` |
| Observability, tracing, Prometheus metrics | `src/api/app/telemetry.py`, `/metrics`, agent traces |
| Hash-chained audit, tamper evidence | `src/api/app/audit_chain.py`, `audit.py` |
| FastAPI, Python, Pydantic | `src/api/app/`, `src/api/tests/` |
| React, Vite, component tests | `src/api/console-ui/`, Vitest + Testing Library |
| Azure, Bicep, azd, Container Apps, Cosmos DB | `infra/bicep/`, `azure.yaml` |
| CI/CD, Docker | `.github/workflows/ci.yml`, `Dockerfile`, `compose.yaml` |

### How to write the resume line

Use a measured fact and link evidence:

> Built a governed memory and agent runtime for Azure AI agents with a
> 7-step bounded loop, hash-chained audit, MCP tools, and an eval gate in CI
> (330+ backend tests, Vitest frontend suite, 6/6 memory and 12/12 planner
> eval scenarios).

Then link the file or pull request you touched. A recruiter can check it; an
engineer will ask how the loop, the audit chain, and the eval gate work.

## 6. Honest gap list (keep this in the pitch)

- No live `azd up`, Foundry, Search, Cosmos vector, failover, or cost per
  1,000 turns run yet.
- Zero paying customers, no signed pilot, no case study, no measured retention.
- Gateway JWT validation, WORM audit anchor, and the tool-calling loop are
  roadmap items.
- Pricing and ROI numbers are models, not results.

## Related docs

- [founder-brief.md](founder-brief.md)
- [roi-model.md](roi-model.md)
- [features.md](features.md)
- [vc-swarm.md](vc-swarm.md)
- [founder-features.md](founder-features.md)
