# Vision and goals

This is the one page that every other document answers to. A feature, a pull
request, or a roadmap item is in scope only when it serves one of the six
pillars below and names its evidence and its ROI lever.

## Vision

**Every Azure AI agent works with memory an enterprise can trust: grounded,
cheap, auditable, and proven by evals.**

## Mission

Give a team the smallest complete layer for Microsoft Foundry agents that
remembers users safely, shows what enters the model window, refuses unsafe
input, proves quality with evals, and survives an audit — then let them deploy
it into their own Azure tenant with zero secrets in code.

## Who we serve

| Buyer | Pain today | What they get |
| --- | --- | --- |
| Founder / CTO (design partner) | Agent pilots stall after the demo: no memory, no evals, no audit, no cost story | A working reference stack, a local demo in 2 minutes, a pilot plan, and an ROI model |
| Platform or AI engineer | Rebuilds memory, quotas, audit, and MCP glue for every agent | REST API, 8 MCP tools, clients, Bicep modules, tests |
| Compliance or security lead | Agents store secrets, cannot prove who changed what, no private path | Secret refusal, hash-chained audit, private network option, retention, purge, export |
| Enterprise sponsor | Cannot see a payback number it trusts | ROI model with formulas and a pilot measurement plan (docs/roi-model.md), not a vendor quote |

## Six pillars

Every shipped and planned feature in [features.md](features.md) and
[roadmap.md](roadmap.md) carries one of these pillar IDs.

| Pillar | Promise | Evidence today | Planned work |
| --- | --- | --- | --- |
| **P1 Grounded memory** | Agents remember the right fact, not stale facts | Typed memory lifecycle, supersede, TTL, forget, export, consolidate | Durable Cosmos verification, SDKs, real tokenizer |
| **P2 Context engineering and harness** | What enters the model window is chosen, bounded, and visible | Context packet (budget, drops, hash), bounded six-step turn loop with trace | Turn returns the packet; multi-step tool loop with step limits |
| **P3 Guardrails and human-in-the-loop** | Unsafe input is refused; high-impact actions need a second person | Secret and injection refusal, quotas, plan approval with separation of duties | API gateway JWT, policy-as-code packs |
| **P4 Proof by evals** | Quality is a gate in CI, not a claim | 6 memory + 12 planner golden scenarios in CI, eval endpoint, console gate | Model-graded rubric evals, live quality report |
| **P5 Tamper-evident audit and enterprise controls** | Every change is logged, linked, and hard to hide | SHA-256 hash chain per tenant and user, verify endpoint, private network, Defender, purge job | WORM or Confidential Ledger anchor, three-region restore drill, cost per 1,000 turns |
| **P6 Azure-native, plan-first operations** | One command to deploy; one sentence to plan; no surprise bill | 12 Bicep modules, azd, policy baseline, intent-to-cloud planner, cost model | GPU and Azure ML modules, Front Door failover drill, live cost measurement |

## Principles

1. **Deterministic first.** Rules answer before a model does. Same input, same
   plan hash, same context hash.
2. **Plan, approve, execute.** The product never deploys infrastructure. A
   human reviews and a second human approves.
3. **Say what is true.** Every number is either in a test you can run or
   labelled *not verified*. No invented prices, no unproven production claims.
4. **Show the work.** Turn trace, context packet, audit chain, eval results,
   and released docs are product surfaces, not internals.
5. **Data stays the customer's.** TTL, forget, export, purge, private network,
   managed identity, zero secrets in code.
6. **No gimmicks.** No blockchain write, no autonomous deployment, no secret
   storage, no training on customer data.

## Goals (next 12 months, targets not yet verified)

| ID | Goal | Metric | Serves |
| --- | --- | --- | --- |
| G1 | Prove the stack in a real tenant | A live `azd up` run passes docs/release-checklist.md cloud gates | P1, P5, P6 |
| G2 | Make ROI measurable | Cost per 1,000 turns measured in 5 pilots; ROI model inputs replaced with pilot data | P4, P6 |
| G3 | Make the trust story complete | Hash chain anchored in WORM or Confidential Ledger; gateway JWT on by default | P3, P5 |
| G4 | Grow the design-partner circle | 10 active design partners, 3 industries, 1 published case study | all |
| G5 | Keep quality a gate | Eval gates stay green in CI on every push; coverage gate at 95% or more | P4 |

North-star metric: **verified governed turns** — turns that pass a hook we can
measure: a recorded trace, a valid audit chain, and a passing eval gate. It
beats a vanity count of requests because it only counts work we can audit and
prove.

## How this aligns the docs

| Question | Answer |
| --- | --- |
| What is shipped, and where is the proof? | [features.md](features.md) |
| What is next, in what order, with what exit gate? | [roadmap.md](roadmap.md) |
| How much money does a client save per month? | [roi-model.md](roi-model.md), calculator: `scripts/roi_calculator.py` |
| Why this company, why now, what is the business? | [founder-brief.md](founder-brief.md) |
| Why is each design choice made? | [docs/adr/](adr/) |
| How does a pilot get measured? | [roi-model.md](roi-model.md), [release-checklist.md](release-checklist.md) |

## Non-goals

- A general agent framework or a model.
- Storing secrets or credentials for customers.
- Hidden prompts or black-box context.
- Claims that need a live Azure account until that account has run the cloud
  gates.

## Change rule

A new feature is complete in documentation only when it has: a pillar ID, a
row in [features.md](features.md), a roadmap entry if work remains, an ROI
lever or value driver in [roi-model.md](roi-model.md) when it saves money, a
test or eval that proves it, and a changelog entry.
