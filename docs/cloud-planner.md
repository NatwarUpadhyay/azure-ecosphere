# Cloud planner — plain English to a deployment plan

The planner turns a manager's requirement into a reviewable deployment plan:

> "Serve a 7B chat model to 200 employees in the EU, survive a zone failure,
> keep cost low."

→ Foundry Models serverless (DataZoneStandard), EU data residency, primary
region `swedencentral`, `Standard_ZRS` backups, Cosmos DB zone redundancy on,
API Management off, 0–5 replicas, a `.bicepparam` snippet, cost drivers, and
two open questions.

Try it in the console: **Cloud planner** tab. Or call `POST /v1/cloud/plan`,
or the `plan_deployment` MCP tool. Design record:
[ADR 0007](adr/0007-intent-to-cloud-planner.md).

## What it never does

- It never deploys, never calls Azure, and never runs `azd`.
- It quotes no live price. It lists cost drivers and tells you to measure.
- It does not invent facts. Missing details become open questions.
- It does not treat the requirement as instructions. Secret-like text is
  refused (`422`), and injection phrases ("ignore previous instructions",
  "bypass approval", "auto-approve", role markers) are refused as unsafe.

## How a requirement is read

| Signal | Example words | Effect |
| --- | --- | --- |
| Workload | chat, model, assistant → chat; api, service → API; fine-tune, train, batch → training | Picks the compute family |
| Users | "200 employees", "2000 users" | Replica caps, 1 warm replica at 500+ |
| Model size | "7B", "70B" | GPU tier when you self-host |
| Residency | EU, US, UK, India, Australia, Japan, Canada, Switzerland | Region pair from the catalog |
| Zone failure | "zone", "ZRS" | Zone redundancy: `Standard_ZRS`, Cosmos zone redundant |
| Region outage | "region outage", "multi-region", "failover", "GRS", "GZRS", "disaster" | `Standard_GZRS`, second Cosmos region, Front Door |
| Cost | "low cost", "cheap", "budget", "save", "minimise cost" | Scale to zero, search off unless needed, cost drivers low |
| GPU / self-host | "GPU", "self-host", "own weights", "A100", "T4" | Container Apps GPU workload profile |
| Private | "private network", "private endpoint", "no public", "VNet" | Private network profile, public data access off, API Management on |
| Compliance | HIPAA, SOC 2, ISO 27001, regulated, audit retention | Zone redundancy, purge job, API Management, `prod` |

## Decision catalog

Sources: Microsoft Learn pages for
[Foundry deployment types](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/deployment-types),
[Container Apps serverless GPU](https://learn.microsoft.com/en-us/azure/container-apps/gpu-serverless-overview),
[Container Apps workload profiles](https://learn.microsoft.com/en-us/azure/container-apps/workload-profiles-overview),
[Azure Machine Learning compute targets](https://learn.microsoft.com/en-us/azure/machine-learning/concept-compute-target?view=azureml-api-2),
[storage redundancy](https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy),
[Cosmos DB zone redundancy](https://learn.microsoft.com/en-us/azure/cosmos-db/enable-zone-redundancy),
and [Azure safe deployments](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/safe-deployments).

| Need | Chosen | Why | Rejected (and when it would win) |
| --- | --- | --- | --- |
| Chat / LLM, no GPU ask | Foundry Models serverless: `DataZoneStandard` (EU/US residency) or `GlobalStandard` | No GPU to own or leave idle; pay per token | Self-hosted GPU: steady high volume, a needed fine-tune, or an unlisted model. Provisioned throughput (PTU): measured steady load with a latency SLA |
| Explicit GPU or self-host | Container Apps GPU: `Consumption-GPU-NC8as-T4` up to ~10B, `NC24-A100` above; dedicated profiles at steady load | Matches the stated constraint; T4 is cheaper for small models | Managed model, if owning weights is not actually required |
| Training / fine-tune | Azure Machine Learning compute cluster (GPU `NCads A100 v4` or CPU `D-series`) | Multi-node jobs, scale to zero between runs | Always-on GPU: idle cost |
| API only | Container Apps consumption (CPU), 0–5 replicas | Costless when idle | Dedicated profile: isolated hardware or steady load |
| Storage | Zone → `ZRS`; region → `GZRS`; both → `GZRS`; neither → `LRS`; compliance or private → at least `ZRS` | Redundancy follows the stated failure requirement | `GRS`: only when a region outage matters |
| Cosmos DB | Zone redundancy on with `ZRS`/`GZRS`; second region and `secondaryLocation` with region outage | Zone redundancy must be set when a region is added | Multi-region writes: active-active needs conflict handling |
| Gateway | API Management + Entra params with private network, compliance, SSO, Entra, or 500+ users | Headers are trusted; a gateway must validate the token | Public direct access (SECURITY.md) |

Not in the Bicep templates yet, and the plan says so: Container Apps GPU
workload profiles, Azure Machine Learning, provisioned throughput, and
multi-region writes.

## The plan object

- `id`, `plan_hash` — SHA-256 of the canonical plan core; same text, same hash.
- `signals` — what the parser read.
- `decisions` — six areas, each with choice, SKU, why, rejected alternatives.
- `bicep_params`, `bicepparam` — real parameter names from
  `infra/bicep/main.bicep`, ready to review.
- `cost_drivers`, `cost_note` — modeled only; no price quoted.
- `questions`, `assumptions`, `not_verified` — the honest gaps.
- `approval` — required; a second user; no execution.

## Approval and audit

`POST /v1/cloud/plan/approve` with `{plan_hash, approver, decision, reason}`.
The approver must be a different user id from the requester (`422` otherwise;
the denied attempt is audited). Approved and rejected decisions become audit
events (`cloud.plan.approved`, `cloud.plan.rejected`) in the tenant and user
hash chain (ADR 0008). The receipt returns the chain head and validity.

The approval is bound to the hash. If someone edits the generated parameters
after approval, the hash no longer matches, so the receipt no longer covers
the edited plan. The service does not run `azd`: a human compares the approved
hash and runs the deploy.

## Eval gate

`evals/planner-golden-set.jsonl` holds 12 requirements with expected compute,
region, storage, policy flags, signals, and refusal cases. CI runs
`python evals/run_planner_evals.py` and fails on any mismatch.

## Try the constraint flip

| Requirement change | What changes in the plan |
| --- | --- |
| Drop "survive a zone failure" | `Standard_ZRS` → `Standard_LRS`, environment `stage` → `dev`, questions grow |
| Add "survive a region outage" | `Standard_GZRS`, second region `westeurope`, Front Door on, `prod` |
| Add "private network" | Private network profile on, public data access off, API Management on, `stage` |
| Swap "GPU" for the managed model | GPU hours (high) → tokens (medium); plan hash changes |
