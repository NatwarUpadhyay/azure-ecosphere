# CLAUDE.md

Read **[AGENTS.md](AGENTS.md)** first. It has the commands, the repo map, the
ground rules, and the recipes. This file only repeats the three things an
agent most often needs:

- Demo: `make demo` → http://localhost:8000 (local in-memory mode, no Azure).
- Checks: `make test` (277 tests, 95% coverage gate), `make evals`
  (6/6 memory, 12/12 planner), `make docs`, `make console` (size budget).
- Honesty rule: live Azure is **not verified**; never claim it, never invent
  prices, never write tokens to files. No unrequested deploys.

Machine-readable map for any LLM: [llms.txt](llms.txt).
Skills: [skills/ecosphere-memory/SKILL.md](skills/ecosphere-memory/SKILL.md),
[skills/ecosphere-cloud-planner/SKILL.md](skills/ecosphere-cloud-planner/SKILL.md).
