# ADR 0001 — Bicep and azd as the deployment path

Status: accepted
Date: 25 December 2026

## Context

Companies that copy Ecosphere must deploy the same stack into their own Azure
tenant with few steps. The repo needs one infrastructure language and one
deploy command.

## Decision

Use Bicep modules under `infra/bicep/` and the Azure Developer CLI (`azd`) with
`azure.yaml`. Environments (dev, stage, prod) come from parameter files. GitHub
Actions runs tests and the eval gate, then deploys with `azd`.

## Alternatives

| Option | Why not chosen |
| --- | --- |
| Terraform | Good multi-cloud tool, but an extra state backend to govern. This stack is Azure-only. |
| Portal / manual | Not repeatable. Cannot be reviewed or tested. |
| ARM JSON templates | Bicep compiles to ARM and is much easier to read. |

## Consequences

- No remote state to manage. Azure Resource Manager keeps deployment state.
- Reviewers read Bicep directly.
- A team that must use Terraform can port the modules; the service contracts
  stay in the Bicep comments and `docs/az-305-mapping.md`.
