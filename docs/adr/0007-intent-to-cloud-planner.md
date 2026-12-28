# 7. Intent-to-cloud planner: deterministic rules with a human approval gate

- Status: accepted (v1.1.0)
- Date: 2026-12-28

## Context

A manager should be able to write a requirement in plain English, for example
"Serve a 7B chat model to 200 employees in the EU, survive a zone failure, keep
cost low", and get a full deployment plan: compute (CPU, GPU, or managed
model), storage redundancy (ZRS, GRS, GZRS), region, network and policies, the
Bicep parameters, cost drivers, and open questions.

Microsoft's own tools in 2025–2026 use the same safe shape: the model is a
requirements interviewer and proposal generator, never the executor. Azure
Copilot's Deployment Agent shows a workload plan and needs approval before it
generates IaC; Azure SRE Agent runs in review mode by default; Pulumi and
Bedrock ask for per-action confirmation. Studies of LLM-generated Terraform
found misconfigurations in most samples and schema errors in most failures.
Natural-language input is also an injection surface.

## Decision

1. **A deterministic rule engine, not a language model.** `app/planner.py`
   parses the requirement into a fixed set of signals (workload type, users,
   model size, data residency, zone or region failure, cost sensitivity, GPU,
   private networking, compliance, steady load) and maps them through a
   catalog to Azure options and to the real parameters of
   `infra/bicep/main.bicep`. The same text always yields the same plan and the
   same SHA-256 plan hash. No model call, no network call.
2. **A plan is a proposal, never an execution.** There is no endpoint that
   deploys. The output ends with a `.bicepparam` snippet that a human reviews
   and runs with `azd up`.
3. **Ask, do not invent.** Missing facts become open questions. A plan always
   names what is not verified: no live prices, no quota check, no Azure call.
4. **Approval is a separate user.** `POST /v1/cloud/plan/approve` refuses the
   requester as approver (separation of duties) and writes the decision into
   the audit hash chain (ADR 0008). Denied attempts are audited too.
5. **Input is untrusted.** Secret-like text is refused with 422 before the
   planner sees it (same guard as memory writes). Injection phrases ("ignore
   previous instructions", "bypass approval", "auto-approve", role markers) are
   refused as unsafe.
6. **The plan is available over REST and MCP.** `POST /v1/cloud/plan` and the
   `plan_deployment` MCP tool (the eighth tool) return the same plan.

## Catalog choices (sources in docs/cloud-planner.md)

- Chat or LLM without an explicit GPU, self-host, or fine-tune need →
  Foundry Models serverless: `DataZoneStandard` for EU or US residency,
  `GlobalStandard` otherwise. Rejected alternative: self-hosted GPU, which
  only pays off at steady high volume, a needed fine-tune, or an unlisted
  model.
- Explicit GPU or self-host → Container Apps GPU workload profile:
  `Consumption-GPU-NC8as-T4` for models up to about 10B,
  `Consumption-GPU-NC24-A100` above that; dedicated profiles for steady load.
- Training or fine-tune → Azure Machine Learning compute cluster (GPU or CPU).
- Storage and Cosmos DB: zone failure → ZRS + Cosmos zone redundancy; region
  outage → GZRS + second Cosmos region + Front Door; both → GZRS and both;
  neither → LRS. Compliance or private networking implies at least zone
  redundancy.
- GPU and training options are recommended by the plan but are not yet in the
  Bicep templates; the plan says so.

## Consequences

- Adding a residency area, a workload rule, or an Azure option is a code and
  test change with a versioned catalog (`planner_version`), not a prompt edit.
- A requirement outside the rule set gets questions, not a guess. That is the
  intended behaviour.
- A model-based interpreter can be added later as an optional front step that
  produces the same fixed signals; the rules, the hash, and the approval gate
  stay.

## Rejected alternatives

- **LLM writes the Bicep directly.** High misconfiguration rate, no
  reproducibility, and a prompt-injection path to infrastructure.
- **NL-to-SQL against a CMDB.** There is no CMDB here, and text-to-SQL adds an
  injection surface without solving the decision problem.
- **Auto-apply after approval.** Approval is bound to a plan hash, but the
  execution credential stays with a human operator running `azd`.
