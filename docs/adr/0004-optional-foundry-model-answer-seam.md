# ADR 0004 — Optional Foundry model answer behind one seam

Status: accepted (25 December 2026)

## Context

The MVP answer step is deterministic: it replies from memory writes and recall
hits with no model call. That keeps the demo free and repeatable, but a
reviewer will ask how a real model fits in. The model must not own memory
logic, and the flow must still work when the model is missing, slow, or down.

## Decision

- Keep `run_turn()` in `src/api/app/harness.py` as the single flow owner.
- Add `src/api/app/answer.py` with a small `AnswerModel` protocol
  (`deployment`, `complete(messages) -> str`) and one implementation:
  `FoundryChatClient`, which calls the Microsoft Foundry chat completions
  endpoint over HTTPS.
- Use the model only for recall answers (a question with memory hits). Writes,
  forgets, and secret refusals keep the short deterministic reply.
- Settings: `ECOSPHERE_ANSWER_MODE` (`auto` default, `model`, `deterministic`),
  `ECOSPHERE_FOUNDRY_ENDPOINT`, `ECOSPHERE_FOUNDRY_DEPLOYMENT`,
  `ECOSPHERE_FOUNDRY_API_VERSION`, optional `ECOSPHERE_FOUNDRY_API_KEY` for
  local tests, and `ECOSPHERE_FOUNDRY_TOKEN_SCOPE`.
- Auth: managed identity (Entra ID Bearer token) by default; API key only for
  local testing.
- On any model error, the harness uses the deterministic reply, sets
  `answer_source = "model_fallback"`, and writes the reason into the answer
  step of the trace.
- `POST /v1/memory/turn` returns `answer_source` and `answer_model`.
  `GET /healthz` returns `answer_mode`.

## Consequences

- Local mode, tests, CI, and the eval gate stay deterministic and offline.
- In Azure, `azd up` sets the endpoint and grants the API identity the
  "Cognitive Services OpenAI User" role, so answers can come from the Foundry
  chat model with no extra configuration.
- Extraction is still rule-based. A model extractor can replace `extract()`
  later behind the same `MemoryIntent` interface.
- A live model call has not been tested against a real Foundry deployment in
  this build (no Azure credentials). The client is covered with a fake HTTP
  transport.
