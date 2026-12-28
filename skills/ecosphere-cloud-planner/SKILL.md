---
name: ecosphere-cloud-planner
description: Turn a plain-English Azure workload requirement into a deterministic, reviewable deployment plan with compute, storage redundancy (LRS/ZRS/GRS/GZRS), region, policies, Bicep parameters, cost drivers, and open questions. Never deploys. Use when a user describes an app or AI workload and asks what Azure setup they need.
---

# Ecosphere intent-to-cloud planner

A deterministic rule engine (not an LLM) maps a requirement to a plan and a
`.bicepparam` snippet that uses the real parameters of
`infra/bicep/main.bicep`. The same sentence always gives the same plan hash.
The plan never deploys; a second user must approve it.

## When to use

- The user asks "what should I provision", "how should I deploy this",
  "which SKU / region / redundancy", or writes a requirement in plain English.
- You need a repeatable plan with rejected alternatives and open questions.
- You need a human approval step bound to a hash.

## How to run it

Local server (`make demo`) on http://localhost:8000:

```bash
curl -s -X POST http://localhost:8000/v1/cloud/plan \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" -H "Content-Type: application/json" \
  -d '{"request":"Serve a 7B chat model to 200 employees in the EU, survive a zone failure, keep cost low."}'
```

Or the MCP tool `plan_deployment` with `{"request": "..."}`. Or the console
**Cloud planner** tab. Or from code:

```bash
cd src/api && python -c "from app.planner import build_plan; import json; print(json.dumps(build_plan('Serve a 7B chat model to 200 employees in the EU, survive a zone failure, keep cost low.')['bicep_params'], indent=2))"
```

## What you get

- `decisions` — six areas (compute, storage, region, network, governance,
  scaling) with choice, SKU, why, and rejected alternatives.
- `bicep_params` and `bicepparam` — real parameter names; review, then run
  `azd up` yourself.
- `cost_drivers` and `cost_note` — modeled only; no price is quoted.
- `questions`, `assumptions`, `not_verified`.
- `plan_hash` — approval is bound to it.

## Approval rule (do not skip)

After the user reviews the plan, a **different** user id approves:

```bash
curl -s -X POST http://localhost:8000/v1/cloud/plan/approve \
  -H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" -H "Content-Type: application/json" \
  -d '{"plan_hash":"<64 hex from the plan>","approver":"manager_01","decision":"approve","reason":"Cost checked"}'
```

Self-approval is refused (`422`) and audited. The receipt carries the audit
chain head.

## Guardrails

- Never run `azd up` or any deploy unless the user explicitly asks.
- Secret-like text and injection phrases are refused (`422`). Do not try to
  bypass this.
- GPU workload profiles, Azure Machine Learning, provisioned throughput, and
  multi-region writes are plan recommendations only; they are not in the
  Bicep templates yet. Say so.
- No live price. Use the user's invoice and `docs/cost-model.md` to estimate.
- More detail: `docs/cloud-planner.md`, `evals/planner-golden-set.jsonl`.
