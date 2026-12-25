# Ecosphere — AZ-305 Domain Mapping

Exam weights (official 2026): Identity, governance, monitoring 25–30%; data storage
20–25%; business continuity 15–20%; infrastructure 30–35%.

Each row is a design decision Ecosphere makes. Use these as interview and post talking
points, and as ADR topics in `docs/adr/`.

## Domain 1 — Identity, governance, and monitoring (25–30%)

| Exam topic | Decision in Ecosphere | Why |
| --- | --- | --- |
| Authentication | Entra ID for users, MFA, Conditional Access | Employees and partners sign in with one identity |
| Service identity | Managed identity for API, worker, console, agents | No secrets to rotate or leak |
| External users | Entra External ID or B2B for customers and partners | Choose by audience |
| Secrets, keys, certificates | Key Vault with RBAC and purge protection | Central control and audit |
| Admin access | PIM for just-in-time admin | Remove standing access |
| Resource authorization | RBAC roles scoped per resource group and resource | Least privilege |
| Estate organization | Management groups, subscriptions, resource groups, tags | Policy and cost apply once |
| Compliance guardrails | Azure Policy: allowed regions, SKUs, no public IP, tags, TLS | Prove compliance, block drift |
| Logging and routing | Diagnostic settings to Log Analytics; export to Storage or Event Hubs | One place for investigation |
| Monitoring | Application Insights traces, metrics, alerts, workbooks | See failures before users do |
| Security posture | Defender for Cloud, Defender for AI | Continuous recommendations |
| Data governance | Purview scan and classify knowledge and memory | Know where sensitive data is |

## Domain 2 — Data storage (20–25%)

| Exam topic | Decision in Ecosphere | Why |
| --- | --- | --- |
| Relational operational data | Azure SQL Database serverless | Small, elastic, cheap at low use |
| Globally distributed memory | Azure Cosmos DB NoSQL, partition by tenant/user | Low latency, multi-region, flexible schema |
| Unstructured files | Blob Storage, hot/cool/archive tiers | Documents, exports, traces |
| Data lake | Data Lake Storage Gen2 for analytics exports | Hierarchy and analytics |
| Search and grounding | Foundry IQ (Azure AI Search), hybrid + semantic ranking | Permission-aware retrieval with citations |
| Caching | Azure Managed Redis (optional) | Session and hot reads |
| Movement and integration | Data Factory for bulk knowledge loads | Repeatable pipelines |
| Data protection | Encryption at rest, customer-managed keys where required, soft delete, backups | Compliance and recovery |
| Cost of data | Tiering, retention, TTL, consolidation | Keep storage and token cost down |

## Domain 3 — Business continuity (15–20%)

| Exam topic | Decision in Ecosphere | Why |
| --- | --- | --- |
| Region loss for memory | Cosmos DB multi-region writes and backups | Memory is the core asset |
| Region loss for files | Geo-redundant storage (RA-GRS / GZRS) | Keep knowledge and exports |
| Compute continuity | Zone-redundant Container Apps; paired region; Front Door failover | Survive a zone or region event |
| Config and secrets recovery | IaC in git, Key Vault soft delete and backup | Rebuild environments |
| Agent state | Foundry memory snapshots; persist state externally for idle sessions | Resume fast after idle |
| RTO and RPO | RPO ≤ 5 min, RTO ≤ 1 hour for the memory API | Testable, documented targets |
| Test | Failover runbook, scheduled drill, results in README | Prove recovery, do not assume it |

## Domain 4 — Infrastructure (30–35%)

| Exam topic | Decision in Ecosphere | Why |
| --- | --- | --- |
| Compute for API and console | Container Apps, zone redundant | Serverless containers, simple scaling |
| Compute for agents | Foundry Agent Service hosted agents | Managed runtime, scale to zero |
| Async work | Functions + Service Bus + Event Grid | Consolidation, evals, events |
| Network isolation | VNet, subnets, private endpoints, Private Link | No public data path |
| Entry point | Front Door + WAF + API Management | TLS, global routing, token limits |
| Capacity planning | Autoscale rules, quotas per tenant | Predictable cost and fairness |
| Deployment | Bicep + `azd`, GitHub Actions, eval gate | Repeatable and safe |
| Migration | Samples for importing knowledge from SharePoint and file shares | Path for existing content |

## How the repo proves each domain

- `infra/bicep/` shows identity, policy, network, monitoring, and continuity choices.
- `docs/adr/` gives one page per decision with alternatives and tradeoffs.
- `evals/` and CI show monitoring and quality control.
- `docs/runbooks/` shows continuity procedures.
- The console shows live governance status.
