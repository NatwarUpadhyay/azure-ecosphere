# ADR 0003 — Rule-based extractor and deterministic harness turn (MVP)

Status: accepted (25 December 2026)

## Context

A reviewer must be able to test the whole memory flow without an Azure
subscription, an API key, or a model deployment. The flow must also be visible,
not hidden inside a prompt.

## Decision

- Add `POST /v1/memory/turn`. One call runs receive → extract → remember →
  recall → answer and returns a step trace.
- Extraction is rule-based (`src/api/app/extraction.py`): explicit "remember",
  preferences and facts become profile memory, "to X, do Y" becomes procedure
  memory, and "forget ..." becomes a delete. Slot keys come from a small
  keyword list (currency, language, timezone, city, answer_style, tone).
- The answer is deterministic and built only from stored memory and recall
  hits. No model call happens.
- `POST /v1/evals/run` runs the golden set on demand; the console shows it.

## Consequences

- The full demo runs offline in about 10 seconds and every step is explainable.
- Extraction quality is limited to the rules. A Foundry model-based extractor
  can replace `extract()` behind the same `MemoryIntent` interface without
  changing the service, store, or API shape.
- The answer step is a clear seam for a later Foundry model call; memory logic
  stays independent of the model.
