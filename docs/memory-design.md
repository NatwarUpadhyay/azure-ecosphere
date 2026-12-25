# Ecosphere — Memory Design

This document turns current research and Microsoft Foundry memory features into a
working memory model. Every design choice lists its source.

## 1. Memory types

| Type | Scope | Example | Store | Lifetime |
| --- | --- | --- | --- | --- |
| Session | One thread | "User is comparing plan A and B" | Agent session + memory store | Thread, then summarized |
| User profile | One user, all threads | "Prefers short answers; EUR currency" | Memory store + Cosmos DB | TTL, default 180 days |
| Procedural | One task type | "Check coverage, then deps, then API breaks" | Memory store + Cosmos DB | Versioned, reviewed |
| Episodic | One user or team, events | "Ticket 123 escalated on 12 Mar; fix was X" | Cosmos DB + search index | TTL, consolidated |

Sources: Foundry Agent Service memory types (user profile, chat summary, procedural);
the survey *Memory in the Age of AI Agents* (factual, experiential, working memory).

## 2. Memory item schema

```json
{
  "id": "mem_01J...",
  "tenantId": "contoso",
  "userId": "u_482",
  "type": "profile | procedure | episode",
  "content": "Prefers short answers and EUR currency",
  "entities": ["currency", "answer_style"],
  "sourceTurnId": "turn_991",
  "confidence": 0.92,
  "status": "active | superseded | deleted",
  "createdAt": "2026-12-25T10:00:00Z",
  "updatedAt": "2026-12-25T10:00:00Z",
  "lastUsedAt": null,
  "expiresAt": "2027-06-23T10:00:00Z",
  "useCount": 0,
  "reviewStatus": "auto | pending | approved | rejected"
}
```

## 3. Lifecycle

1. **Extract** after each turn: a small model pulls durable facts, preferences, and
   procedures from the turn. Skip greetings, guesses, and secrets.
2. **Write** to the memory store and mirror structured records to Cosmos DB.
3. **Supersede** when a new fact conflicts: mark the old item `superseded` and link it
   to the replacement. Never silently keep both active.
4. **Recall** at turn start: profile first, then relevant episodes, then relevant
   procedures. Rank by relevance, confidence, recency, and use count.
5. **Use** updates `lastUsedAt` and `useCount`.
6. **Consolidate** offline (queue worker): merge duplicates, drop low-value items,
   compress clusters into summaries. Target about 16% store reduction.
7. **Forget** on request or at TTL: mark deleted, hard delete on schedule, write an
   audit record, and re-run the stale-memory check.

Sources: hybrid episodic + relational memory with consolidation (AACL 2026);
ReMe utility-based refinement (ACL 2026); Foundry TTL and item-level CRUD.

## 4. Procedural memory

- A procedure stores *when to use* (task context, preconditions, signals) and *what to
  do* (ordered steps, required checks, tool usage).
- Each run that follows a procedure records success or failure.
- Success raises the score. Failure flags the step for review.
- A procedure is promoted only after review (`reviewStatus: approved`).
- Procedures are versioned. Old versions stay for audit.

Source: Foundry procedural memory (Build 2026, +7–14% absolute success on Tau-bench at
near-baseline cost); ReMe (ACL 2026) shows utility-based refinement beats passive
accumulation.

## 5. Retrieval

Two routes, both audited:

- **Semantic route:** memory store recall plus vector search over episodic memory.
- **Explicit route:** agent asks for a specific key or source (for example, "get the
  saved currency preference"). Supports exact, explainable reads.

Source: AutoMEM (AACL 2026) finds agent-controlled retrieval with both raw and indexed
views gives the best cross-scenario rank.

## 6. Evaluation

Golden set in `evals/golden-set.jsonl` covers four competencies:

| Competency | Test | Source |
| --- | --- | --- |
| Accurate retrieval | Recall a fact from 10 turns back | MemoryAgentBench |
| Test-time learning | Learn a rule mid-conversation and apply it | MemoryAgentBench |
| Long-range understanding | Summarize a multi-session history correctly | MemoryAgentBench |
| Selective forgetting | Stop using a fact after "forget" and after TTL | MemoryAgentBench, Memora |
| Multi-session action | Use an earlier learned step to finish a later task | MemoryArena |
| Stale memory | Do not reuse a superseded fact | Memora (FAMA) |

Metrics per run: recall accuracy, stale-memory rate, groundedness, token cost, latency.

## 7. Privacy and control

- One memory store per agent; one partition per tenant and user.
- TTL default 180 days for profile memory, 30 days for episodes, procedures never
  expire but are reviewed.
- "Forget me" deletes memory items, clears summaries, and re-runs the stale-memory test.
- Do not store secrets, payment data, or health data unless a tenant policy allows it.
- Every read, write, and delete writes an audit event to Log Analytics.

## 8. Failure handling

- Model extractor fails: keep the turn in session memory; retry from the queue.
- Memory store unavailable: answer with session memory and a warning; queue the write.
- Conflicting facts: supersede, do not append. Flag for review if confidence is low.
- Recalled memory contradicts the current message: trust the current message and
  supersede the old item.
