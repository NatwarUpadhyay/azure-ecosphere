# Knowledge agent

This folder holds the declarative definition of the Ecosphere knowledge agent.
It is the agent that answers policy and product questions with citations from
Foundry IQ and uses the Ecosphere memory API for user memory.

## Status

| Phase | State |
| --- | --- |
| Definition (prompt, tools, memory contract) | Done |
| Foundry Agent Service wiring (create agent, deploy, test) | Phase 4 |
| Copilot Studio / Teams channel | Phase 4 |

## How it fits

```
user -> Copilot / Teams / console -> Foundry Agent Service (this agent)
                                       |- knowledge_base (Foundry IQ)
                                       |- recall_memory / remember_memory / forget_memory
                                       `- model (gpt-4o-mini via model router)
```

## Memory contract

- Identity comes from the gateway (`X-Ecosphere-Tenant`, `X-Ecosphere-User`),
  never from the model.
- Secrets are refused by the API. The agent must not try to store them.
- A new value for the same key slot supersedes the old value.

## Wiring checklist (Phase 4)

1. Deploy the stack: `azd up`.
2. Create a Foundry IQ knowledge base from your policy documents and name it
   in `agent.yaml` (`knowledge_base`).
3. Register the agent in the Foundry project and set `ECOSPHERE_API_URL`,
   `TENANT_ID`, and `USER_ID` per session.
4. Run the golden set in `evals/golden-set.jsonl` as the acceptance test.
5. Publish to Teams through Copilot Studio and attach the knowledge base.
