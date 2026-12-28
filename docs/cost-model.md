# Cost model — drivers, not quotes

The planner lists **cost drivers** and never prints a dollar total. Here is
why, and how to turn the drivers into a number you can trust.

## Why no price in the plan

- Azure prices change and vary by region, currency, agreement, and tier.
- A quoted rate goes stale and fails the same honesty test as an unverified
  claim. The release checklist still lists "cost per 1,000 turns" as an open
  cloud gate.
- "200 employees" does not price a workload. You need turns per user per day,
  prompt and output tokens per turn, embedding volume, retention, and whether
  knowledge retrieval is on.

## The formula

Monthly cost ≈

1. **Model tokens** — `turns × (prompt_tokens × input_rate + output_tokens × output_rate)`.
   Serverless Foundry models bill per token; batch deployments are cheaper for
   offline work; provisioned throughput (PTU) is a reserved hourly cost.
2. **Container Apps** — `active_replicas × vCPU × hours × vCPU_rate` plus memory.
   Scale to zero makes idle cost near zero; `apiMinReplicas = 1` adds a fixed
   floor.
3. **Cosmos DB** — serverless request units in one region; a second region or
   zone redundancy raises the floor. Storage per GB per month.
4. **Backup storage** — `LRS` lowest, `ZRS` medium, `GRS`/`GZRS` highest.
5. **Private endpoints and API Management** — fixed monthly per endpoint and
   per gateway instance, even at zero traffic.
6. **Azure AI Search** — free tier for a demo; basic or higher for private
   endpoints.
7. **Logging and egress** — Log Analytics ingestion; traffic that leaves the
   region.

## How to measure cost per 1,000 turns

1. Deploy to your subscription (`azd up`) with the planner's parameters.
2. Run `scripts/load_test.py` for 1,000 turns on stage.
3. Record turns, tokens (prompt and output), RU/s, and replica-seconds for the
   run from the portal or `GET /v1/usage` and `/metrics`.
4. Multiply by the rates on your invoice for that month and region.
5. Write the date, region, answer mode (`deterministic`, `model`), embedding
   mode, and knowledge on/off next to the number. A cost number without those
   assumptions is not evidence.

## Planner drivers and what moves them

| Driver | Impact in the planner | What lowers it | What raises it |
| --- | --- | --- | --- |
| Foundry model tokens | medium | Deterministic answer mode, shorter answers, batch for offline work | Knowledge on, long prompts, PTU |
| GPU hours | high | Serverless GPU, scale to zero, managed model instead | Dedicated always-on profile |
| Container Apps replicas | low | `apiMinReplicas = 0` | `apiMinReplicas = 1`, high replica cap |
| Cosmos DB | low → medium | One region, LRS backups | Zone redundancy, second region |
| Private endpoints + APIM | medium | Off for demos | On for private network, compliance, SSO |
| AI Search | low | Off unless knowledge is needed; free tier | Basic tier for private endpoints |
| Purge job / logs / egress | low | Default log retention | Long retention, cross-region traffic |

The planner rule `cost_sensitive` (words like "low cost", "cheap", "budget")
turns AI Search off unless the requirement asks for knowledge, keeps replicas
at 0, and picks `LRS` when no failure requirement is stated. It never trades
away a stated availability requirement for cost: a zone requirement still
gets `ZRS` and the plan shows LRS as the rejected cheaper option.
