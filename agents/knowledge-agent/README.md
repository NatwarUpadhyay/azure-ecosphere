# Knowledge agent

This folder holds the declarative definition of the Ecosphere knowledge agent.
It is the agent that answers policy and product questions with citations from
a knowledge index and uses the Ecosphere memory API for user memory.

## Status

| Phase | State |
| --- | --- |
| Definition (prompt, tools, memory contract) | ✅ Done |
| OpenAPI tool spec (`ecosphere-tools.openapi.yaml`) | ✅ Validated in CI |
| Foundry Agent Service wiring (create agent, deploy, test) | 🧭 Portal steps in [docs/foundry-agent.md](../../docs/foundry-agent.md); not verified live |
| Copilot Studio / Teams channel, Microsoft 365 Copilot | 🧭 Portal steps in [docs/foundry-agent.md](../../docs/foundry-agent.md); not verified live |

## How it fits

```
user -> Copilot / Teams / console -> Foundry Agent Service (this agent)
                                       |- query_knowledge (Azure AI Search index)
                                       |- recall_memory / remember_memory / forget_memory
                                       `- model (gpt-4o-mini via model router)
```

## Memory contract

- Identity comes from the gateway (`X-Ecosphere-Tenant`, `X-Ecosphere-User`),
  never from the model.
- Secrets are refused by the API. The agent must not try to store them.
- A new value for the same key slot supersedes the old value.
- A proposed procedure can be approved or rejected by a human through
  `POST /v1/memory/review`; rejected items leave recall.

## Wiring checklist

1. Deploy the stack: `azd up` (Search is on by default; embeddings deploy with
   Foundry).
2. Create the search index (default name `ecosphere-policies`) and load your
   policy documents.
3. Register the agent in the Foundry project with the OpenAPI tool spec
   [`ecosphere-tools.openapi.yaml`](ecosphere-tools.openapi.yaml) and the
   `instructions` from [`agent.yaml`](agent.yaml). Set `ECOSPHERE_API_URL`,
   `TENANT_ID`, and `USER_ID` per session.
4. Run the golden set in `evals/golden-set.jsonl` as the acceptance test, and
   `POST /v1/evals/run` against the live API.
5. Publish to Teams through Copilot Studio and attach the knowledge index.

Full steps: [docs/foundry-agent.md](../../docs/foundry-agent.md).
