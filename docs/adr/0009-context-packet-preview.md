# 9. Context packet preview: a deterministic, read-only view of the model window

- Status: accepted (v1.2.0)
- Date: 2026-12-28

## Context

"Context engineering" is now standard language in agentic AI (Anthropic, 2025;
AWS Agentic AI Lens; FDE glossaries, 2026). Teams ask which tokens enter the
model window for a given message: which memories, which documents, in what
order, and what was left out. A memory API that cannot answer that question
asks for trust instead of showing evidence.

## Decision

1. **`POST /v1/memory/context` returns a context packet** assembled by
   `app/context_packet.py`, a pure function. Order is fixed: instructions,
   memory, knowledge, user message.
2. **A token budget is enforced with visible drops.** Default 1024 tokens,
   overridable from 64 to 8192. Memory enters in recall score order. Items
   that do not fit are listed as `dropped` with a reason and marked in the
   rendered text. Instructions and the user message are always included.
3. **The token count is labelled as an estimate.** chars/4; the response says
   so in `token_budget.estimator` and `not_verified`.
4. **A SHA-256 `context_hash` covers the assembled decision:** version,
   message, budget, included and dropped ids. Same input, same hash.
5. **The preview is read-only and audited.** The service calls recall with
   `consume=False` (no use-count change, no recall audit or telemetry) and
   records one `memory.context.preview` event in the audit hash chain.
   Secret-like messages are refused (`422`) and audited.
6. **The console shows it.** The **Context** tab renders the budget bar, four
   section cards (included and dropped items), the assembled text with Copy,
   and the estimate disclaimer.
7. **No model call.** This is the assembled harness context, not a trace of a
   model request. `POST /v1/memory/turn` keeps its existing shape.

## Consequences

- Context policy changes (order, defaults, estimator) are code and test
  changes with a `context_version`.
- Adding a new block type means one section, one render rule, and one test.
- The turn endpoint can adopt the packet later without a breaking change.

## Rejected alternatives

- **Reuse the `/v1/memory/recall` response as the packet.** It misses
  instructions, budget, drops, and rendering, and it mutates use counts.
- **Let the model summarize its own context.** It hides what was dropped and
  adds a call to audit.
- **Count tokens with the real tokenizer now.** It adds a provider dependency
  for an estimate whose only job is budgeting a small window.
