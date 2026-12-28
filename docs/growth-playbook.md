# Growth playbook — why small agent-readable repos spread, and what we copied

This page records what recent viral GitHub repos did, which of their patterns
this repo adopted in v1.4.0, the keywords that make a repo findable for
people and for AI coding agents, and a 30-day launch plan. It is honest about
what we have not measured: this repo has no star history yet and this playbook
is not a promise of virality.

## What spread in 2024–2026 (and why)

| Repo (stars at time of source) | The simple thing that worked | Source |
| --- | --- | --- |
| OpenClaw (~388k stars, 81k forks in months) | A personal AI assistant that runs on your devices and connects to the chat apps you already use | GitHub Blog, Aug 2026 |
| Instruction-file repos: `agentsmd/agents.md` (~24k in about a month), `anthropics/skills`, `mattpocock/skills`, `obra/superpowers`, `karpathy-skills` | One small file or folder that tells AI coding agents how to work; copy-paste, zero setup | Up2d8 Aug 2026; StashBase Aug 2026; Pongsak Dec 2026 |
| `mem0` | "The memory layer for AI agents, drop-in", plus an Agent Skills section that teaches Claude Code, Codex, Cursor, Windsurf, OpenCode, and OpenClaw how to build with it | mem0ai/mem0 |
| `browser-use` (~105k), `Firecrawl` (~151k), `spec-kit` (~121k), `markitdown` | One clear job, one install, works in the tool you already open | Repository Radar, Summer 2026 |
| `n8n` templates (14k+ workflows) | Templates are distribution: someone searches a task, finds a workflow, runs it | Studio1 open-source growth loops, Dec 2026 |
| Badge and config loops (Supabase, Prettier, Renovate) | The product leaves a visible file or badge in the user's repo; every file advertises the tool | Studio1, Dec 2026 |

The pattern behind all of them:

1. **One-sentence job.** "Memory for Azure AI agents" beats a list of twelve features.
2. **One command.** `docker compose up`, `make demo`, `uvx ...`, `npx ...`.
3. **Runs where the user already works.** MCP for Claude Desktop, Cursor, and
   VS Code; skills for coding agents; a console for humans.
4. **Agent-readable files.** `AGENTS.md`, `CLAUDE.md`, `llms.txt`, and
   `SKILL.md` files let an AI agent understand and recommend the repo without
   guessing.
5. **A copy-paste prompt.** The human does not have to write an integration
   brief; they paste three lines into their agent.
6. **Local-first, no key, no account.** The demo must work before signup.
7. **Proof next to the claim.** Tests, eval gates, and a page that says what
   is not verified.
8. **Honest limits.** It is what makes the proof believable and survives a
   skeptical CTO.

## What v1.4.0 adds to the repo

| Asset | Why it helps | File |
| --- | --- | --- |
| `AGENTS.md` | The instruction file coding agents look for: commands, repo map, rules, recipes | [AGENTS.md](../AGENTS.md) |
| `CLAUDE.md` | Claude Code reads this file; it points to `AGENTS.md` | [CLAUDE.md](../CLAUDE.md) |
| `.github/copilot-instructions.md` | GitHub Copilot reads this file in the repo | [.github/copilot-instructions.md](../.github/copilot-instructions.md) |
| `llms.txt` | The llmstxt.org map: one fetch gives any LLM the pitch, quickstart, proof, and links | [llms.txt](../llms.txt) |
| Two Agent Skills | Teach Claude Code, Codex, Cursor, and other skill-aware agents how to connect memory and how to run the planner | [skills/ecosphere-memory/SKILL.md](../skills/ecosphere-memory/SKILL.md), [skills/ecosphere-cloud-planner/SKILL.md](../skills/ecosphere-cloud-planner/SKILL.md) |
| Ready MCP configs | Copy one file into Claude Desktop, Cursor, or VS Code | [integrations/mcp/](../integrations/mcp/README.md) |
| `compose.yaml` + `Makefile` | One command to see it work: `docker compose up --build` or `make demo` | [compose.yaml](../compose.yaml), [Makefile](../Makefile) |
| Repo description and 20 topics | GitHub search and topic pages; updated with agent-era terms | GitHub repo settings |
| README "For AI agents" section | The human (or the agent) sees the three-step path: read `llms.txt`, paste the prompt, fork | README |
| This playbook | Repeatable growth actions with numbers to watch | this file |

A repository topic, description, star, or fork is not a product claim. Keep
the honesty rules in [vision-and-goals.md](vision-and-goals.md) on every
channel.

## Keyword map

What a person or an AI agent types into GitHub search, a search engine, or a
chat box — and where the answer lives in this repo.

| Search phrase | Where it is answered |
| --- | --- |
| memory for AI agents, agent memory, LLM memory | README hero, `llms.txt`, `skills/ecosphere-memory`, repo topics `agent-memory`, `llm-memory` |
| MCP server, MCP memory server, model context protocol | `/mcp`, `docs/mcp.md`, `integrations/mcp/`, topics `mcp`, `mcp-server`, `model-context-protocol` |
| context engineering, context window, token budget | `docs/context-engineering.md`, `POST /v1/memory/context`, console **Context** tab |
| agent harness, agent loop, guardrails, evals | `docs/agent-harness.md`, harness turn trace, `evals/` |
| Claude Code skill, agent skills, AGENTS.md, llms.txt | `skills/`, `AGENTS.md`, `CLAUDE.md`, `llms.txt`, `.github/copilot-instructions.md` |
| human-in-the-loop, approval gate, separation of duties | `POST /v1/cloud/plan/approve`, `docs/cloud-planner.md` |
| audit log, tamper-evident, compliance | `audit_chain.py`, `GET /v1/memory/audit/verify` |
| Microsoft Foundry memory, Azure AI agents, Azure reference architecture | README, `infra/bicep/`, `docs/az-305-mapping.md`, topics `azure`, `microsoft-foundry` |
| intent-to-cloud, plain English to infrastructure, Bicep parameters | `docs/cloud-planner.md`, `app/planner.py`, planner eval gate |
| drop-in, local-first, no API key, docker one command, template | `docker compose up`, `make demo`, **Use this template** button, zero Azure cost local mode |
| ROI, cost per 1,000 turns, payback | `docs/roi-model.md`, `scripts/roi_calculator.py` |

## The copy-paste prompt (put this in front of your agent)

```
Read llms.txt and AGENTS.md in this repo, then tell me:
1) in 5 lines, what Ecosphere does and what is NOT verified;
2) how to run the local demo and the eval gates;
3) how to connect my own agent to Ecosphere memory over MCP or REST;
4) whether this repo fits my use case, and if yes, what to fork or copy.
```

This works in Claude Code, Codex, Cursor, Copilot chat, or any agent that can
read URLs. It turns the agent into the explainer and the repo into the
recommendation.

## 30-day launch plan

| Days | Action | Measure |
| --- | --- | --- |
| 1 | Ship v1.4.0; set description and topics; enable Discussions | Repo page shows the new pitch; topic pages list the repo |
| 2 | Post the short launch post (docs/linkedin-posts.md) and the Show HN draft | Clicks, stars, clones |
| 3 | Post to r/MCP, r/ClaudeAI, r/AzureAI, r/LocalLLaMA with the local demo, not a pitch | Comments, forks |
| 4–7 | Open a few careful PRs to awesome lists (awesome-mcp-servers, awesome-ai-agents) and to agent skill directories; follow each list's rules | Accepted listings |
| 8–14 | Publish one concrete walkthrough: "Connect Claude Desktop to governed memory in 5 minutes" | Saves, stars |
| 15–21 | Invite 3 design partners for the 30-day pilot (docs/roi-model.md); ask each to fork or star only if useful | Pilot calls, issues |
| 22–30 | Share a real lesson with numbers from the gates; reply to every issue within 24h | Forks, returning visitors |

Measure with the GitHub API (replace the token; never commit it):

```bash
gh api repos/NatwarUpadhyay/azure-ecosphere --jq '{stars: .stargazers_count, forks: .forks_count, watchers: .subscribers_count, topics: .topics}'
gh api repos/NatwarUpadhyay/azure-ecosphere/traffic/views
gh api repos/NatwarUpadhyay/azure-ecosphere/traffic/clones
gh api repos/NatwarUpadhyay/azure-ecosphere/traffic/popular/referrers
```

Star and clone counts measure attention. Forks, pilot calls, and issues from
real teams measure value. Report both, and never buy or trade stars.

## Rules for every channel

- No claim without a check you can run; keep the "not verified" list visible.
- No price or savings number without the inputs and the date.
- No secrets, tokens, or customer data in posts, issues, or commits.
- Say "open source, MIT" and "local demo in 2 minutes" because both are true.
- Ask for feedback, not for stars.
