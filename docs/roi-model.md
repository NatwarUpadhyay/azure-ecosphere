# ROI model — dollars saved per client per month, with formulas you can check

Founders and enterprise sponsors ask one question: **what does this save us
per month, and when do we get the money back?** This page gives the model,
the formulas, the inputs you must supply, and a 30-day plan to replace every
assumption with measured data.

**Read this first.** The tables below are **illustrative**. Every dollar in
them is an input assumption, not a measured fact and not a vendor price.
Ecosphere is open source (MIT) and has no price list yet: the platform fee
rows are placeholders that a buyer or founder replaces. The calculator prints
this disclaimer on every run.

Calculator: `scripts/roi_calculator.py` (pure Python, no dependencies).

## The headline numbers

| Metric | Formula | What a buyer does with it |
| --- | --- | --- |
| **Dollars saved per client per month** | Sum of monthly value levers below | The number a sponsor repeats to finance |
| **Monthly net benefit** | Monthly benefit − (platform fee + Azure run cost) | Is this worth doing at all |
| **Payback period (months)** | Deployment cost ÷ monthly net benefit | When the investment returns |
| **12-month ROI (%)** | (12 × monthly net + one-time build avoided) ÷ (deployment cost + 12 × monthly cost) × 100 | Compares this with other projects |
| **Cost per 1,000 turns** | Monthly cost ÷ turns per month × 1,000 | Unit economics; a goal on the roadmap (R3, R18) |
| **Total cost of ownership (TCO)** | Platform fee + Azure run + deployment + human review + operations | The full cost side, not just the licence |
| **Cost per resolved ticket** (support use case) | Total cost ÷ tickets resolved without a human | The standard support-agent measure |
| **Deflection rate** | Tickets resolved by the agent ÷ total tickets × 100 | Share of volume handled without a human |

## Five value levers

| Lever | Formula (monthly unless noted) | Example of an input you supply | Evidence to replace the assumption |
| --- | --- | --- | --- |
| 1. Model tokens saved by context engineering | `turns × (tokens_without − tokens_with) ÷ 1,000,000 × price_per_1M_input_tokens` | Prompt tokens per turn before and after memory; your token price | Invoice, `/v1/usage`, turn traces, context packet sizes |
| 2. Staff time saved | `hours_saved_per_month × loaded_hourly_cost` | Hours saved answering faster with memory; loaded pay rate | Ticket or task timing before and after |
| 3. Audit and compliance prep saved | `audit_hours_saved_per_month × audit_hourly_cost` | Hours to gather evidence and answer an audit request | Auditor or compliance time log |
| 4. Engineering build and maintenance avoided | one-time: `build_weeks × 40 × engineer_rate`; monthly: `engineer_hours_saved × engineer_rate` | Weeks not spent building memory, audit, and MCP glue | Your backlog estimate and payroll rate |
| 5. Cloud right-sizing from plans | `monthly_azure_spend × rightsizing_reduction` | Current Azure spend in scope and the share removed | Azure cost export before and after |

Off by default: token price, Azure spend, platform fee, run cost, deployment
cost. You turn a lever on with a real number.

## Illustrative scenario A — department pilot (200 users)

Inputs (assumptions, not facts): 200 users, 3 turns per user per day, 21 days,
12,000 prompt tokens per turn without memory and 4,000 with memory and a
context packet, token price $3.00 per 1M, 40 staff hours saved per month at
$45, 6 audit hours at $60, 16 engineer hours at $85, 8 engineer-weeks of
build avoided, no cloud right-sizing, platform fee $2,500, Azure run cost
$600, deployment cost $15,000.

| Line | Value |
| --- | --- |
| Monthly value levers | $3,822.40 (tokens $302.40, staff $1,800, audit $360, maintenance $1,360) |
| Monthly cost | $3,100.00 |
| Monthly net benefit | $722.40 |
| One-time build avoided | $27,200.00 |
| 12-month ROI | 68.7% |
| Payback period | 20.8 months |
| Cost per 1,000 turns (cost side) | $246.03 |

## Illustrative scenario B — enterprise (1,500 users)

Inputs (assumptions): 1,500 users, same turns and token assumptions, 300
staff hours saved at $45, 12 audit hours at $60, 24 engineer hours at $85, 8
engineer-weeks avoided, $40,000 monthly Azure spend with 15% right-sizing,
platform fee $6,000, Azure run cost $2,500, deployment $25,000.

| Users | Monthly benefit | Monthly cost | Monthly net | Payback | 12-month ROI | Cost per 1,000 turns |
| --- | --- | --- | --- | --- | --- | --- |
| 200 | $10,862.40 | $8,500.00 | $2,362.40 | 10.6 months | 43.7% | $674.60 |
| 500 | $14,016.00 | $8,500.00 | $5,516.00 | 4.5 months | 73.5% | $269.84 |
| 1,500 | $24,528.00 | $8,500.00 | $16,028.00 | 1.6 months | 172.9% | $89.95 |

Cost per 1,000 turns falls as usage grows because the fixed cost spreads over
more turns. That is the unit-economics story: value grows with usage, fixed
cost does not.

## When the numbers do not work

The model is allowed to say no. With 100 users, 2 turns per day, 10 staff
hours saved, a $4,000 platform fee, $1,200 run cost, and $20,000 deployment,
the result is: monthly net **−$2,929.20**, 12-month ROI **−9.6%**, payback
**n/a**. A pilot at that size should start on the free local mode or a smaller
run cost before any subscription.

## How a 30-day pilot replaces assumptions with data

1. **Day 0 — baseline.** Record turns per user per day, prompt tokens per
   turn, time per task, audit prep hours, and Azure spend for the scope. Keep
   invoices and the Azure cost export.
2. **Day 1–7 — install.** Run `azd up` in the customer tenant (the cloud gates
   in [release-checklist.md](release-checklist.md)), turn on the eval gates,
   and set the usage and quota limits.
3. **Day 8–28 — operate.** Read `/v1/usage`, `/metrics`, audit event counts,
   context packet token counts, and the eval results weekly. Time a sample of
   tasks with the team.
4. **Day 29 — recompute.** Run `scripts/roi_calculator.py` with the measured
   inputs and the customer's real rates. Write the date, region, and inputs
   next to every number.
5. **Day 30 — decide.** Keep, expand, or stop. A number without its inputs and
   date is not evidence.

## What big enterprises ask for

| Ask | Where the answer lives |
| --- | --- |
| ROI, payback, NPV | This page; add a discount rate for NPV in the same cash-flow table |
| Cost per 1,000 turns | Formula here; measurement is roadmap R3 and R18 |
| TCO and hidden costs | TCO row above; human review and operations are named, not hidden |
| Risk reduction | Secret refusal, injection refusal, hash-chained audit, private network, quotas (features F17–F32) |
| Audit evidence | Audit verify endpoint, export, retention and purge; external anchor is roadmap R5 |
| Time to first value | Local demo in 2 minutes; `azd up` deployment; planner for a plan in one sentence |
| Data boundaries | Data stays in the customer tenant; managed identity; no secrets stored |
| Proof of quality | Two eval gates in CI; eval endpoint in the console |
| Exit path | Open source MIT, Azure-native components, export of all data; no lock-in |

## What is not verified

- No live Azure cost per 1,000 turns has been measured. The cloud gates in
  [release-checklist.md](release-checklist.md) are open.
- No vendor price exists. Platform fee and run cost are buyer inputs.
- No pilot ROI case study exists yet. Goal G2 in
  [vision-and-goals.md](vision-and-goals.md) is to publish one.
- Time savings depend on the workflow. Measure before you claim.

## Run the calculator

```bash
python scripts/roi_calculator.py --help
python scripts/roi_calculator.py --users 1500 --turns-per-user-day 3 \
  --price-per-million-input-tokens 3.0 --hours-saved-per-month 300 \
  --loaded-hourly-cost 45 --audit-hours-saved-per-month 12 --audit-hourly-cost 60 \
  --engineer-hours-saved-per-month 24 --engineer-hourly-cost 85 \
  --build-weeks-avoided 8 --monthly-azure-spend 40000 --rightsizing-reduction 0.15 \
  --platform-fee-monthly 6000 --run-cost-monthly 2500 --deployment-cost 25000
python scripts/roi_calculator.py --json ...   # same inputs, machine-readable output
```

The script clamps negative inputs to zero, returns `n/a` for ROI or payback
when the denominator is zero or the monthly net is negative, and never makes
a network call.
