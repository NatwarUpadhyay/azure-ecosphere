# The agent harness, the loop, and the guardrails

This page maps the vocabulary of current agentic-AI research and practice to
the code in this repository. Each term points to something you can run and
read here.

## Harness

The **agent harness** (also called the scaffold) is the software around the
model: it assembles the context, exposes tools, runs the loop, checks the
output, and stops the run. A prompt can ask for a rule. The harness enforces
it. Anthropic describes an agent harness as the system that "processes inputs,
orchestrates tool calls, and returns results"

In Ecosphere, the harness is:

| Part of the harness | Where it lives | What it does |
| --- | --- | --- |
| Information layer | `app/context_packet.py` | Chooses what enters the model window: instructions, memory, knowledge, message |
| Loop driver | `app/harness.py` (`run_turn`) | Runs one turn through six steps and returns the answer with a trace |
| Tools | `app/mcp.py` (`POST /mcp`) | Eight MCP tools with schemas, read-only annotations, and error results |
| Memory | `app/service.py` | Remember, recall, supersede, forget, expire, consolidate |
| Guardrails | `app/service.py` (`looks_sensitive`), `app/planner.py`, identity checks | Refuse secrets, refuse injection phrases, refuse self-approval |
| Feedback layer | `app/evals.py`, `evals/`, `app/telemetry.py` | Golden-set evals, planner evals, counters and `/metrics` |

The default answer is deterministic: no model is required. When a Foundry
model is configured (`answer.py`), it writes the reply from the same context
and falls back to the deterministic reply if the call fails.

## The loop

`POST /v1/memory/turn` runs one bounded loop per message:

```
receive -> extract -> remember -> recall -> knowledge -> answer
```

- **Done condition:** the answer step runs once. The loop does not spin.
- **Step limit:** the turn has a fixed six-step trace; the model, when used,
  is called once (no unbounded tool loop in this version).
- **State:** memory items, session id, and the trace are returned to the caller.
- **Error policy:** secret-like content is refused and audited; a quota hit
  returns `429`; a failed model call falls back; a failed knowledge search
  continues with memory only.
- **Handoff:** high-impact work (deployment plans) stops at a human approval
  gate. The loop never executes cloud changes.

## Tools and permissions

- The MCP endpoint is one HTTP route with eight tools. Input schemas are
  validated; unknown fields are rejected.
- `plan_deployment` is annotated read-only. No tool can deploy or change
  infrastructure.
- Identity comes from the `X-Ecosphere-Tenant` and `X-Ecosphere-User` headers.
  In Azure, API Management and Entra ID must inject them after token
  validation (`infra/bicep/`), and `SECURITY.md` states this.

## Guardrails and human-in-the-loop

- Input checks: secret-like content (`422`, audited), injection phrases in
  plan requests (`422`, audited).
- Action previews: the planner returns a plan and Bicep parameters before
  anything runs; the context preview shows the exact model window before a
  turn.
- Human approval: `POST /v1/cloud/plan/approve` needs a second user id.
  Self-approval is denied and audited.
- Audit: every action is an event in a per-tenant SHA-256 hash chain
  (`docs/adr/0008-hash-chained-audit.md`).

## Evals and tracing

- Memory eval gate: `evals/golden-set.jsonl`, 6 scenarios, run in CI.
- Planner eval gate: `evals/planner-golden-set.jsonl`, 12 scenarios, run in CI.
- Tracing: every turn returns its step trace; audit events carry ids, hashes,
  and reasons.

These are outcome and regression evals on a fixed golden set. They are not a
model-graded rubric eval and they do not measure a live model's quality.

## What is not here

- No autonomous multi-step tool loop or sub-agents.
- No live Azure proof: `azd up`, failover, and cost are still open cloud gates.
- Identity headers are trusted until a gateway is in front.
