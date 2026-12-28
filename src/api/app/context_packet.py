"""Context packet: show exactly what the agent harness puts into the model window.

Context engineering is the practice of deciding which tokens enter the context
window, in which order, and at what cost. This module assembles a small,
deterministic packet for one user message:

1. instructions  - the fixed system rules (always included)
2. memory        - recalled memory items, best score first, until the budget is full
3. knowledge     - retrieved passages with citations, when a knowledge client is configured
4. user_message  - the message itself (always included)

Every block is counted against a token budget. Items that do not fit are listed
as dropped, with a reason, so a reviewer can see what was left out. The token
count is a chars/4 estimate, not the model tokenizer; no model is called here.

The same message, memory, and knowledge always give the same context hash.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable

CONTEXT_VERSION = "1"
TOKEN_ESTIMATOR = "chars/4 estimate (not the model tokenizer)"
DEFAULT_BUDGET_TOKENS = 1024
MAX_MEMORY_ITEMS = 5
MAX_KNOWLEDGE_PASSAGES = 3

ASSEMBLY_ORDER = ["instructions", "memory", "knowledge", "user_message"]

INSTRUCTIONS = (
    "You are an assistant that uses the user's stored memory. "
    "Use only recalled memory and retrieved knowledge for facts about the user. "
    "Never store or repeat secrets. If memory is empty, say so."
)

NOT_VERIFIED = (
    "Token counts use a chars/4 estimate. The provider tokenizer, prompt caching, "
    "and model-side context limits are not measured here."
)


def estimate_tokens(text: str) -> int:
    """Estimate tokens as characters / 4, rounded up. Honest, cheap, deterministic."""
    if not text:
        return 0
    return (len(text) + 3) // 4


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _memory_line(item: dict[str, Any]) -> str:
    slot = f"/{item['key']}" if item.get("key") else ""
    return f"- [{item['type']}{slot}, score {item['score']:.2f}] {item['content']}"


def _knowledge_line(item: dict[str, Any]) -> str:
    return f"- [{item['title']}] {item['content']}"


def build_context_packet(
    *,
    message: str,
    hits: Iterable[dict[str, Any]],
    citations: Iterable[dict[str, Any]] = (),
    knowledge_configured: bool = False,
    knowledge_error: str | None = None,
    budget_tokens: int = DEFAULT_BUDGET_TOKENS,
) -> dict[str, Any]:
    """Assemble the context packet for one message. Pure and deterministic.

    ``hits`` are recalled memory items with ``id``, ``type``, ``key``, ``content``,
    and ``score``. ``citations`` are knowledge passages with ``id``, ``title``,
    ``content``. The caller (the service) does the retrieval and auditing.
    """
    budget = max(1, int(budget_tokens))
    hit_list = list(hits)
    citation_list = list(citations)

    sections: list[dict[str, Any]] = []
    rendered_parts: list[str] = []
    hash_material: dict[str, Any] = {
        "version": CONTEXT_VERSION,
        "message": message,
        "budget_tokens": budget,
    }

    # 1. Instructions: always included.
    instructions_tokens = estimate_tokens(INSTRUCTIONS)
    sections.append(
        {
            "kind": "instructions",
            "label": "System instructions",
            "tokens": instructions_tokens,
            "included": 1,
            "total": 1,
            "items": [{"id": "instructions", "content": INSTRUCTIONS, "status": "included", "tokens": instructions_tokens}],
        }
    )
    rendered_parts.append("[instructions]\n" + INSTRUCTIONS)
    hash_material["instructions"] = INSTRUCTIONS
    used = instructions_tokens

    # 2. Memory: best score first, until the budget is full.
    memory_items: list[dict[str, Any]] = []
    memory_included = 0
    for hit in hit_list:
        line = _memory_line(hit)
        tokens = estimate_tokens(line)
        if used + tokens <= budget:
            used += tokens
            memory_included += 1
            memory_items.append(
                {
                    "id": hit["id"],
                    "type": hit["type"],
                    "key": hit.get("key"),
                    "content": hit["content"],
                    "score": hit["score"],
                    "tokens": tokens,
                    "status": "included",
                }
            )
        else:
            memory_items.append(
                {
                    "id": hit["id"],
                    "type": hit["type"],
                    "key": hit.get("key"),
                    "content": hit["content"],
                    "score": hit["score"],
                    "tokens": tokens,
                    "status": "dropped",
                    "reason": "outside token budget",
                }
            )
    sections.append(
        {
            "kind": "memory",
            "label": "Recalled memory",
            "tokens": sum(item["tokens"] for item in memory_items if item["status"] == "included"),
            "included": memory_included,
            "total": len(memory_items),
            "items": memory_items,
        }
    )
    included_memories = [item for item in memory_items if item["status"] == "included"]
    if included_memories:
        rendered_parts.append("[memory]\n" + "\n".join(_memory_line(item) for item in included_memories))
    dropped_memory = len(memory_items) - memory_included
    if dropped_memory:
        rendered_parts.append(f"[memory omitted: {dropped_memory} item(s) over budget]")
    hash_material["memory_included"] = [item["id"] for item in included_memories]
    hash_material["memory_dropped"] = [item["id"] for item in memory_items if item["status"] == "dropped"]

    # 3. Knowledge: retrieved passages, when a knowledge client is configured.
    knowledge_items: list[dict[str, Any]] = []
    knowledge_included = 0
    if knowledge_configured and not knowledge_error:
        for citation in citation_list:
            line = _knowledge_line(citation)
            tokens = estimate_tokens(line)
            if used + tokens <= budget:
                used += tokens
                knowledge_included += 1
                knowledge_items.append(
                    {
                        "id": citation["id"],
                        "title": citation["title"],
                        "content": citation["content"],
                        "tokens": tokens,
                        "status": "included",
                    }
                )
            else:
                knowledge_items.append(
                    {
                        "id": citation["id"],
                        "title": citation["title"],
                        "content": citation["content"],
                        "tokens": tokens,
                        "status": "dropped",
                        "reason": "outside token budget",
                    }
                )
    sections.append(
        {
            "kind": "knowledge",
            "label": "Knowledge passages",
            "configured": bool(knowledge_configured),
            "error": knowledge_error,
            "tokens": sum(item["tokens"] for item in knowledge_items if item["status"] == "included"),
            "included": knowledge_included,
            "total": len(knowledge_items),
            "items": knowledge_items,
        }
    )
    included_knowledge = [item for item in knowledge_items if item["status"] == "included"]
    if included_knowledge:
        rendered_parts.append("[knowledge]\n" + "\n".join(_knowledge_line(item) for item in included_knowledge))
    dropped_knowledge = len(knowledge_items) - knowledge_included
    if dropped_knowledge:
        rendered_parts.append(f"[knowledge omitted: {dropped_knowledge} passage(s) over budget]")
    hash_material["knowledge_included"] = [item["id"] for item in included_knowledge]
    hash_material["knowledge_dropped"] = [item["id"] for item in knowledge_items if item["status"] == "dropped"]

    # 4. User message: always included, even when it pushes past the budget.
    message_tokens = estimate_tokens(message)
    used += message_tokens
    sections.append(
        {
            "kind": "user_message",
            "label": "User message",
            "tokens": message_tokens,
            "included": 1,
            "total": 1,
            "items": [{"id": "message", "content": message, "status": "included", "tokens": message_tokens}],
        }
    )
    rendered_parts.append("[user_message]\n" + message)

    context_hash = hashlib.sha256(_canonical(hash_material).encode("utf-8")).hexdigest()

    return {
        "context_version": CONTEXT_VERSION,
        "query": message,
        "context_hash": context_hash,
        "assembly_order": list(ASSEMBLY_ORDER),
        "token_budget": {
            "limit_tokens": budget,
            "used_tokens": used,
            "remaining_tokens": max(0, budget - used),
            "over_budget": used > budget,
            "estimator": TOKEN_ESTIMATOR,
        },
        "counts": {
            "memory_candidates": len(hit_list),
            "memory_included": memory_included,
            "memory_dropped": dropped_memory,
            "knowledge_included": knowledge_included,
            "knowledge_dropped": dropped_knowledge,
        },
        "sections": sections,
        "rendered": "\n\n".join(rendered_parts),
        "knowledge": {"configured": bool(knowledge_configured), "error": knowledge_error},
        "notes": [
            "Memory items enter in score order. Dropped items stay out of the model window.",
            "No model call and no write happen when a context packet is built.",
        ],
        "not_verified": NOT_VERIFIED,
    }
