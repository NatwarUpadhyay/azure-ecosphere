# 🏛 Enterprise baseline: gateway, policy, Defender, environments, purge

This page covers the platform controls around the memory API. Each piece is
in the repo; none was run against a live Azure subscription from this build.

## API Management AI gateway

`modules/apim.bicep` deploys API Management in front of the Container Apps URL.
Enable it in `main.bicep`:

```bicep
param deployApiManagement = true
param apimSku = 'Consumption'        // or Developer, Basic, Standard, Premium
param entraTenantId = '<tenant-guid>'
param entraAudience = 'api://<app-client-id>'
param apimPublisherEmail = 'ops@example.com'
param apimPublisherName = 'Ecosphere'
```

The API-level inbound policy does four things:

| Policy | What it does |
| --- | --- |
| `rate-limit-by-key` | 60 calls per minute per subscription key (`callsPerMinute`) |
| `quota-by-key` | 20,000 calls per day per subscription key (`callsPerDay`) |
| `validate-jwt` | Validates the Entra ID bearer token when tenant and audience are set |
| `set-header` | Deletes client values for `X-Ecosphere-Tenant` / `X-Ecosphere-User`, then sets them from the `tid` and `oid` claims |

Operations cover memory turn, remember, recall, forget, items, audit, export,
consolidate, review, knowledge query, usage, and evals. The gateway URL is the
`apiManagementUrl` output. Create a subscription (product) in the portal or CLI
to get the `Ocp-Apim-Subscription-Key` value.

Notes:

- The Consumption tier is serverless and cannot join a VNet. For a fully
  private gateway use Developer or Standard and add VNet injection; the API
  container app still has public ingress in this template
  (`ingress.external = true`) so the console stays reachable. Set it to
  `false` when the gateway is inside the VNet.
- `/metrics` and `/v1/admin/purge` are deliberately not exposed through APIM.
- Validate the JWT policy against your token issuer in stage before production.

## Azure Policy baseline

`infra/policy/baseline.bicep` is a subscription-scope template. It creates a
custom policy definition (no built-in IDs) and assigns it to one resource
group:

| Rule | Detail |
| --- | --- |
| Allowed locations | Resources must be in `allowedLocations` |
| Required tags | `project`, `environment`, `owner`, `managedBy`, `workload` |
| Public network access | Cosmos DB, Key Vault, Storage, Foundry, and Search should set public access to disabled when `auditPublicNetwork = true` |

```bash
az deployment sub create \
  --location eastus \
  --template-file infra/policy/baseline.bicep \
  --parameters resourceGroupName=<rg> allowedLocations='["eastus"]' policyEffect=Audit
```

The default effect is `Audit`. Switch to `Deny` in stage/prod after the
existing resource group is compliant. Existing resources are not tagged by the
baseline; apply tags in `main.bicep` (already done) and remediate old resources.

## Defender for Cloud

Defender plans are subscription-scope and billed per resource or per token, so
they live in a separate template: `infra/security/defender.bicep`. It enables
`CloudPosture`, `Containers`, `CosmosDbs`, `KeyVaults`, `StorageAccounts`
(sub plan `DefenderForStorageV2`), and `AI` (Defender for AI Services). Each
plan has an `enable...` parameter; set it to `false` to leave that plan alone.

```bash
az deployment sub create \
  --location eastus \
  --template-file infra/security/defender.bicep \
  --parameters enableAiServices=true enableStorage=true
```

Or with the Azure CLI directly:

```bash
az security pricing create -n CloudPosture --tier Standard
az security pricing create -n Containers --tier Standard
az security pricing create -n CosmosDbs --tier Standard
az security pricing create -n KeyVaults --tier Standard
az security pricing create -n StorageAccounts --tier Standard --subplan DefenderForStorageV2
az security pricing create -n AI --tier Standard
az security pricing list --query "value[].{name:name,tier:pricingTier,subPlan:subPlan}" -o table
```

Defender for AI Services is billed per 1,000 tokens scanned and includes a
30-day trial capped at 75 billion tokens. Prices and plan options change; check
current pricing before you enable paid plans. The template compiles; the plans
were not enabled against a live subscription from this build.

## Multi-environment deploy

| Environment | Parameter file | Main settings |
| --- | --- | --- |
| dev | `infra/bicep/params/dev.bicepparam` | memory store, public data access, scale to zero, free Search |
| stage | `infra/bicep/params/stage.bicepparam` | Cosmos DB store, private network, API Management, basic Search |
| prod | `infra/bicep/params/prod.bicepparam` | Cosmos DB store, private network, API Management, GZRS storage, warm replicas |

With `azd`:

```bash
azd env new ecosphere-stage
azd env set AZURE_LOCATION eastus
azd up
```

With GitHub Actions: `.github/workflows/deploy.yml` deploys one chosen
environment with OIDC login (no stored client secret). Follow the setup notes at
the top of the workflow file.

CI (`.github/workflows/ci.yml`) compiles `main.bicep`, the policy baseline, and
all three parameter files on every push.

## Hard purge job

`forget` hides items from recall at once, but the record stays for audit and
export. `POST /v1/admin/purge` hard-deletes inactive items (deleted,
superseded, expired) older than the retention window.

- Set `ECOSPHERE_ADMIN_TOKEN` on the API (the `adminToken` Bicep parameter or
  the `ECOSPHERE_ADMIN_TOKEN` repository secret in the deploy workflow). When it
  is empty, the endpoint returns `503`.
- Call it with the same value in `X-Ecosphere-Admin-Token`. A wrong or missing
  token returns `401`.
- Retention defaults to `ECOSPHERE_PURGE_RETENTION_DAYS` (30). Override per
  call with `?retention_days=7` and optionally restrict to one tenant with
  `?tenant_id=contoso`.
- The purge writes an audit event `memory.purge` with the count. Active items
  are never purged.

Example schedule (run daily from your scheduler; the gateway does not expose
this path):

```bash
curl -s -X POST "$API/v1/admin/purge" -H "X-Ecosphere-Admin-Token: $ECOSPHERE_ADMIN_TOKEN"
```

A Container Apps Job or GitHub Actions schedule can run the same command.

### Scheduled purge job in the template

Set `deployPurgeJob = true` and `adminToken = '<long-random-value>'` in the Bicep
parameters. When the admin token is empty, the job is not created.

- The job is a Container Apps Job named `<name>-api-<suffix>-purge`. It runs
the same image as the API with `python -m app.purge_job`
(`src/api/app/purge_job.py`).
- It runs daily at 03:00 UTC. `purgeSchedule` takes any cron expression in UTC.
- It calls the API's own `POST /v1/admin/purge` URL and sends the admin token
in `X-Ecosphere-Admin-Token`. Set `ECOSPHERE_PURGE_RETENTION_DAYS` or
`ECOSPHERE_PURGE_TENANT_ID` on the job to add the query filters.
- The job exits non-zero when the call fails, so the job run is marked as
failed. Logs and the `memory.purge` audit event show what happened.
- These values are also accepted by the job: `ECOSPHERE_API_URL` and
`ECOSPHERE_ADMIN_TOKEN`. The template sets both for you.

> Not verified yet: the template and the job client are compiled and tested
> locally, but the job has not run against a live Azure subscription.
