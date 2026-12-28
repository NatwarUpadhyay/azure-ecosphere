# Copilot instructions

Follow **[AGENTS.md](../AGENTS.md)** at the repo root: commands, repo map,
ground rules, and recipes.

Short version:

- Local demo: `make demo` (http://localhost:8000, in-memory, no Azure needed).
- Checks: `make test`, `make evals`, `make docs`; `make console` when the UI
  changes.
- Never claim live Azure is verified, never invent prices, never write tokens
  or secrets to files, and do not run deploys unless the user asks.
- Every feature needs a pillar (docs/vision-and-goals.md), a row in
  docs/features.md, tests, and a CHANGELOG entry.
