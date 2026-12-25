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
| Multi-region Cosmos (optional) | `secondaryLocation` parameter switches Cosmos from serverless to provisioned autoscale with a second region | Compiles; live deploy not run |
| Front Door Standard with `/healthz` probe (optional) | `deployFrontDoor = true`, `secondaryApiHostName = '<second region API fqdn>'` | Compiles; live failover not run |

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

The template supports a second region as an opt-in. By default it stays
single-region and serverless. To turn it on:

1. Deploy the primary stack with `secondaryLocation = '<second region>'`
   (for example `westeurope`). Cosmos DB then uses a provisioned autoscale
   container (`autoscaleMaxThroughput`, default 4000 RU/s) with the second
   region at failover priority 1. Serverless accounts cannot be multi-region; the
   module drops the `EnableServerless` capability when a second region is set.
2. Deploy the same stack to a second resource group with `location` set to the
   second region and `secondaryLocation` left empty there. You can keep the
   same `name`; resource names include a hash of the resource group. Note its
   `apiUrl` hostname.
3. In the primary deployment set `deployFrontDoor = true` and
   `secondaryApiHostName = '<second region API fqdn>'`. `modules/frontdoor.bicep`
   deploys Front Door Standard with a `/healthz` health probe, primary origin at
   priority 1, and the secondary origin at priority 2. The `frontDoorUrl` output
   is the entry point.
4. Test the failover: stop the primary API revision or break the primary route,
   confirm Front Door sends traffic to the secondary, then restore.
5. Write down the real RTO from the drill in this file.

Caveats to verify in your subscription: multi-region Cosmos needs the second
region to allow the account; continuous backup (the 5-minute RPO) is available
only on provisioned accounts, so enable it once you leave serverless. Foundry
and Azure AI Search also need a second-region deployment or a cross-region call
strategy; add those to the same drill before calling the stack multi-region.
The Bicep compiles; the Front Door failover was not executed from this build.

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
