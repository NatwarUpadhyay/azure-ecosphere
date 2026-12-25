# 🔁 Continuity and scale runbook

Targets: **RPO ≤ 5 minutes**, **RTO ≤ 1 hour** for the memory API. This runbook
is written for stage and prod; it has **not** been drilled against a live
subscription from this build. Treat the numbers as targets to prove, not
measured results.

## What is already in the template

| Control | Where | State |
| --- | --- | --- |
| Cosmos DB periodic backup (default retention) | `modules/cosmos.bicep` | Deployed with the account |
| Storage GZRS in prod | `storageSku` default for `environment == 'prod'` | In template, compile checked |
| Container Apps min replicas ≥ 1 in stage/prod | `apiMinReplicas` in parameter files | In template |
| Infrastructure rebuild from code | `infra/bicep/`, `azure-devops`/GitHub Actions deploy workflow | Compile checked |
| Small load test | `scripts/load_test.py` | Runs locally against a live API |
| Multi-region Cosmos + Front Door failover | Not in the template | Open (below) |

Cosmos DB serverless accounts use periodic backup. Continuous backup (the
source of the 5-minute RPO) requires a provisioned-throughput account; that is a
cost decision for prod, not a default.

## Restore drill (run in stage first)

1. Note a target timestamp and list stored memories for a test user
   (`GET /v1/memory/items?include_inactive=true`).
2. Restore the Cosmos DB account to a new account from a backup
   (`az cosmosdb restore` for periodic or continuous backup, or the portal
   Restore blade). Keep the restore in a separate resource group.
3. Point a staging API instance at the restored endpoint
   (`ECOSPHERE_COSMOS_ENDPOINT`) and run the eval gate plus a spot check of the
   test user's memories.
4. Record the restore point and elapsed time. Compare with RPO and RTO.
5. Delete the restore resource group when the drill ends.

## Failover steps (second region)

The template is single-region today. To add a second region:

1. Add the second location to the Cosmos DB account `locations` list with
   `failoverPriority: 1`. Use a provisioned-throughput account if you need
   multi-region writes or continuous backup.
2. Deploy the API and Search stack in the second region (a second resource
   group with the same parameter file and `location` changed).
3. Put Azure Front Door in front of both Container Apps URLs, with a health
   probe on `/healthz` and priority-based routing (primary 1, secondary 2).
4. Test the failover: stop the primary API revision or break the primary route,
   confirm Front Door sends traffic to the secondary, then restore.
5. Write down the real RTO from the drill in this file.

Foundry and Azure AI Search also need a second-region deployment or a
cross-region call strategy; add those to the same drill before calling the
stack multi-region.

## Load test

```bash
python scripts/load_test.py --url http://localhost:8000 --turns 200 --concurrency 10
```

The script prints JSON with p50/p95/p99 latency, turns per second, and errors,
and exits non-zero when any call fails. Run it against a deployed stage URL
before sharing numbers. Use the Container Apps replicas and Cosmos RU metrics
to size `apiMaxReplicas`.

## Cost per 1,000 conversations

Not measured yet. To measure it in your subscription:

1. Send a fixed load (`--turns 1000 --concurrency 10`) with a realistic mix of
   writes, recalls, and knowledge queries.
2. Read the cost of that window from Cost Management for: Container Apps,
   Cosmos DB, Foundry chat tokens, Foundry embedding tokens, and Search.
3. Divide by the turn count and multiply by 1,000. Record the date, region,
   model, and replica settings with the number; it is only meaningful with them.

Put the measured figure in the README when you have it. Until then the README
makes no cost claim.
