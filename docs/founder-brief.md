# Founder brief — problem, product, proof, ROI, and the 90-day plan

One page for a co-founder, an angel, or an enterprise sponsor who has five
minutes. Every claim links to something you can run in this repository. Where
a number is an assumption or a target, the text says so.

## The one-liner

**Ecosphere is the governed memory and trust layer for Azure AI agents:
agents remember users across sessions, show what enters the model window,
refuse unsafe input, prove quality with evals, and pass an audit — inside the
customer's own Azure tenant.**

Open source (MIT). Local demo in two minutes with no Azure account.

## The problem (what it costs today)

1. **Agents forget.** Every new session starts blank, so users repeat
   themselves and support or HR teams answer the same questions again.
2. **Pilots stall after the demo.** Teams can build a chat demo, not the
   memory lifecycle, evals, quotas, audit, and MCP tooling an enterprise needs.
3. **Teams rebuild the same glue for every agent.** Memory, context budgeting,
   refusal rules, audit, and telemetry are written again in each project.
4. **Stale facts and secrets are real risk.** An agent that recalls an old
   preference gives a wrong answer; one that stores a password becomes an
   incident.
5. **Cloud plans are guessed.** Over-provisioned SKUs and unexamined
   redundancy add monthly spend that nobody can justify.

## Why now (2025–2026)

- Context engineering is now a named discipline for agents (Anthropic, 2025):
  the job is curating which tokens enter the model window.
- Agent security has a dedicated control family (OWASP LLM01:2026, AI Agent
  Security Cheat Sheet): memory writes are privileged, approval is required
  for high-impact actions.
- Cloud vendors ship plan-and-approve agents by default (Azure Copilot
  Deployment Agent, Azure SRE Agent review mode, AWS Agentic AI Lens
  definitions).
- Forward-deployed engineering has become a standard AI role; the job asks for
  integrations, MCP, agents, evals, guardrails, and customer discovery.
- A repo that ships one complete loop — memory, context, guardrails, evals,
  audit, Azure IaC — is a stronger hiring and co-founder surface than another
  chat wrapper.

## What is live today (v1.3.0)

- **Memory:** typed lifecycle (profile, procedure, episode, session), supersede
  on a key slot, TTL, expire, forget, review, export, purge, consolidation.
- **Context engineering:** context packet preview with an adjustable token
  budget, dropped items with reasons, and a deterministic SHA-256 hash.
- **Harness:** one bounded six-step loop per message with a step trace.
- **MCP:** eight tools over JSON-RPC (`/mcp`), schemas, read-only annotations.
- **Guardrails:** secret and injection refusal, quotas, second-user plan
  approval, strict CSP, no CDN.
- **Audit:** per-tenant SHA-256 hash chain with a verify endpoint and console
  status.
- **Intent-to-cloud planner:** plain English → compute, storage redundancy,
  region, network, policies, `.bicepparam`, cost drivers, questions; no deploy.
- **Azure:** 12 Bicep modules, policy baseline, Defender, private network,
  Front Door and API Management options, `azd`.
- **Proof:** 333 tests, 98% branch coverage, 6/6 memory eval gate, 12/12
  planner eval gate, docs check, bundle-size budget in CI.

Full catalog with files: [features.md](features.md).

## The honest gap (say this before anyone asks)

- No live `azd up`, Foundry, Search, Cosmos vector, failover, or cost per
  1,000 turns run has been recorded yet; the cloud gates are open.
- Identity headers are trusted until an API gateway validates tokens (roadmap
  R2).
- The audit chain is internal until anchored in WORM storage or Confidential
  Ledger (roadmap R5).
- There are zero paying customers and no published pilot ROI yet. Proposed 2026 list pricing exists in [pitch-and-pricing.md](pitch-and-pricing.md); it is unvalidated.

This is a strong, test-covered reference product looking for design partners
and a go-to-market motion. It is not a live revenue business. Stating that
first is what makes the rest credible.

## The money story

The full model with formulas and a 30-day pilot plan is
[roi-model.md](roi-model.md); the calculator is
`scripts/roi_calculator.py`. Headline measures: **dollars saved per client per
month**, payback period, 12-month ROI, cost per 1,000 turns, TCO.

Value levers: model tokens saved by context engineering, staff time saved,
audit prep saved, engineering build and maintenance avoided, and cloud
right-sizing from plans.

**Illustrative settings (input assumptions, not a quote):**

| Setting | Monthly net benefit | Payback | 12-month ROI |
| --- | --- | --- | --- |
| Department pilot, 200 users | $2,362.40 (fixed cost $8,500/mo) | 10.6 months | 43.7% |
| Enterprise, 1,500 users | $16,028.00 (fixed cost $8,500/mo) | 1.6 months | 172.9% |

The point is not the exact figure. It is the shape: value grows with usage,
fixed cost does not, so cost per 1,000 turns falls as adoption grows. The
first 30-day pilot replaces every assumption with measured data (goal G2).

## Who pays, and for what

| Segment | Job to be done | Why they pay |
| --- | --- | --- |
| Mid-size and enterprise Azure teams with internal agents | Ship agents that remember safely and pass security review | Fast path to governed memory + audit evidence they can buy or build with |
| Regulated teams (finance, health, HR) | Keep data in-tenant, prove who changed what | Private network, retention, export, hash-chained audit, approval gate |
| Consultancies and forward-deployed teams | Deliver an agent memory layer per client without rebuilding glue | Open-source core, repeatable deployment, eval gates, planner |
| Teams on other clouds or pure OSS | Same problem, no Azure account needed for local mode | Local-first design; Azure-native depth is the differentiator |

## Business model options (to test with design partners)

1. **Open-core enterprise tier (recommended first):** free MIT core; paid
   enterprise adds SSO and gateway JWT, durable anchored audit, policy packs,
   multi-region, support and SLA. This matches how buyers already procure
   infrastructure software.
2. **Managed controls plane:** per-tenant hosted control plane, billed by
   metered turns or seats. Requires R6, R19.
3. **Deployment and FDE services:** fixed-scope pilots, custom connectors and
   policy packs. A cash engine while the product matures; do not confuse it
   with recurring revenue.

Metrics to track from day one: cost per 1,000 turns (margin), time to first
governed turn in a new tenant (onboarding), pilot-to-paid conversion, net
revenue retention, payback per client. Targets are not verified.

## Competition and wedge

| Alternative | Weakness | Ecosphere wedge |
| --- | --- | --- |
| Build memory in-house on Cosmos and a prompt | Slow, no audit or evals, every team does it again | Complete lifecycle, tests, and docs in one repo |
| Agent frameworks and chat memory libraries | Memory is a side feature; no enterprise audit, no Azure IaC | Governed memory + context + audit + Bicep, measured by evals |
| Cloud-native agent memory services | Strong, but a dependency; limited control over audit internals | Runs in your tenant, transparent code, no lock-in |
| The intent-to-cloud planner alone | Many tools plan infrastructure | Plans end in real Bicep parameters and an approval gate bound to a hash |

Moat candidates: the proof surface (tests, two eval gates, honest docs), the
hash-chained approval receipt pattern, the Azure-native reference stack, and
the design-partner feedback loop.

## 90-day plan

| Days | Goal | Exit gate |
| --- | --- | --- |
| 1–30 | Close the trust gaps | Roadmap R1, R2, R7 shipped; R3 live run recorded with a real cost per 1,000 turns |
| 31–60 | Make ROI measurable | R18 savings view or a pilot report with measured inputs; one design partner live in their tenant |
| 61–90 | Make adoption repeatable | R4 and R6 or R5 shipped; a second pilot starts from the docs alone; case study draft reviewed by the partner |

## What we need (the ask)

- **A co-founder pair:** one product / go-to-market leader who can run
  enterprise discovery and pilots; one platform engineer comfortable with
  Azure, Python, and Bicep. The codebase is small on purpose so both can move
  fast.
- **Three design partners** in Azure shops with internal agents (support, HR,
  IT helpdesk, knowledge assistants) who will let us measure a 30-day pilot.
- **Enterprise sponsor feedback** on what the security review and finance
  spreadsheet need next.

## Links

- Vision and goals: [vision-and-goals.md](vision-and-goals.md)
- Full feature catalog: [features.md](features.md)
- Roadmap with exit gates: [roadmap.md](roadmap.md)
- ROI model and pilot plan: [roi-model.md](roi-model.md)
- Evidence: [release-checklist.md](release-checklist.md), `tests/`, `evals/`
- Code: https://github.com/NatwarUpadhyay/azure-ecosphere
