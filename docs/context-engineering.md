# Context engineering — what enters the model window

**Context engineering** is the practice of deciding which tokens enter an
agent's context window, in what order, and at what cost. Prompt engineering
words one instruction. Context engineering curates the whole window for each
step: instructions, memory, retrieved documents, tool results, and the user
message. Anthropic calls it "the set of strategies for curating and
maintaining the optimal set of tokens during LLM inference".

Ecosphere makes that curation visible. The **Context** tab in the console, or
`POST /v1/memory/context`, builds a **context packet** for one message.

## The packet

```json
{
  "context_version": "1",
  "query": "Which currency should I use?",
  "context_hash": "<sha256>",
  "assembly_order": ["instructions", "memory", "knowledge", "user_message"],
  "token_budget": {
    "limit_tokens": 1024,
    "used_tokens": 105,
    "remaining_tokens": 919,
    "over_budget": false,
    "estimator": "chars/4 estimate (not the model tokenizer)"
  },
  "counts": {
    "memory_candidates": 2,
    "memory_included": 2,
    "memory_dropped": 0,
    "knowledge_included": 0,
    "knowledge_dropped": 0
  },
  "sections": ["..."],
  "rendered": "[instructions]\n...\n[memory]\n- [profile/currency, score 0.68] ...",
  "not_verified": "Token counts use a chars/4 estimate..."
}
```

## How blocks are chosen

| Order | Block | Rule |
| --- | --- | --- |
| 1 | Instructions | Always included. Fixed harness rules. |
| 2 | Memory | Recalled items in score order, until the token budget is full. |
| 3 | Knowledge | Retrieved passages with citations, when a knowledge client is configured. |
| 4 | User message | Always included, even if it pushes the packet over budget. |

- **Budget:** default 1024 tokens, or pass `budget_tokens` (64–8192).
- **Drops are visible:** an item that does not fit is listed with status
  `dropped` and reason `outside token budget`, and the rendered text shows
  `[memory omitted: N item(s) over budget]`.
- **Deterministic hash:** the SHA-256 `context_hash` covers the instructions,
  the message, the budget, and the ids of included and dropped memory and
  knowledge blocks. Same input, same hash. A different budget changes what is
  included, so it changes the hash.
- **Read-only:** the preview runs recall with `consume=False`. Use counts,
  `last_used_at`, and recall telemetry do not change. The preview is audited
  as `memory.context.preview`.
- **Tenant and user scope:** only the caller's active, unexpired memory can
  enter the packet.
- **Input guard:** a message that looks like a secret is refused with `422`
  and audited as `memory.context.rejected`.
- **No model call:** the packet is what a harness would pass to a model. It is
  not a trace of a live model call.

## Try it

1. Open the console and pick the **Context** tab.
2. Pick an example, for example "Which currency should I use?".
3. Compare two budgets: 1024 tokens includes both memory items; 96 tokens
   keeps the profile item and drops the procedure, with the reason shown.

## Honest limits

- The token count is a chars/4 estimate, not the provider tokenizer. Prompt
  caching and model-side limits are not measured.
- The knowledge block is empty in local mode: no Azure AI Search client is
  configured.
- `POST /v1/memory/turn` builds its answer from the same recalled memory and
  knowledge, but the turn does not return this packet yet. The packet endpoint
  is the preview surface; the eval stays on the golden set.

Design record: [ADR 0009](adr/0009-context-packet-preview.md). Harness
vocabulary: [docs/agent-harness.md](agent-harness.md).
