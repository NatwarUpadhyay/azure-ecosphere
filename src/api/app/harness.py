"""The Ecosphere harness turn: one user message in, one answer plus trace out.

Flow for one turn:
1. receive  - validate the message
2. extract  - find remember/forget intents (rule-based, see extraction.py)
3. remember - write facts, refuse secrets, supersede old key values
4. recall   - rank the memories that matter for this message
5. knowledge- optional: retrieve knowledge passages with citations
6. answer   - build a deterministic reply from what was stored and recalled

No model is needed by default. The trace shows every step, so a reviewer can see
how memory changed the answer. Pass a model (see answer.py) to let a Foundry
model write the reply for recall turns; if that call fails, the harness falls
back to the deterministic reply and marks the turn.
"""

from __future__ import annotations

import uuid
from typing import Any

from .answer import AnswerModel, build_messages
from .extraction import MemoryIntent, extract
from .knowledge import KnowledgeClient
from .models import KnowledgeCitation, MemoryItem, MemoryStatus, MemoryType
from .service import (
    InvalidMemoryRequest,
    MemoryService,
    QuotaExceededError,
    SensitiveContentError,
    looks_sensitive,
    tokenize,
)


def _step(key: str, title: str, detail: str, status: str = "ok") -> dict[str, str]:
    return {"key": key, "title": title, "detail": detail, "status": status}


def _superseded_for(service: MemoryService, tenant_id: str, user_id: str,
                    memory_type: MemoryType, key: str | None) -> list[str]:
    if not key:
        return []
    return [
        item.id
        for item in service.list_items(tenant_id=tenant_id, user_id=user_id)
        if item.type == memory_type and item.key == key and item.status == MemoryStatus.active
    ]


def _match_forget_ids(service: MemoryService, tenant_id: str, user_id: str, text: str) -> list[str]:
    """Find existing items that overlap with a forget sentence."""
    wanted = set(tokenize(text))
    if not wanted:
        return []
    ids: list[str] = []
    for item in service.list_items(tenant_id=tenant_id, user_id=user_id):
        tokens = set(tokenize(item.content)) | set(tokenize(item.key or ""))
        if wanted & tokens:
            ids.append(item.id)
    return ids


def run_turn(
    service: MemoryService,
    *,
    tenant_id: str,
    user_id: str,
    message: str,
    session_id: str | None = None,
    model: AnswerModel | None = None,
    knowledge: KnowledgeClient | None = None,
) -> dict[str, Any]:
    """Run one harness turn and return the answer, trace, and memory changes."""
    text = (message or "").strip()
    if not text:
        raise InvalidMemoryRequest("message must not be empty")
    session_id = session_id or "sess_" + uuid.uuid4().hex[:12]

    steps: list[dict[str, str]] = [
        _step("receive", "Message received", f"{len(text)} characters from tenant '{tenant_id}', user '{user_id}'")
    ]
    remembered: list[MemoryItem] = []
    rejected: list[str] = []
    limited: list[str] = []
    forgotten = 0
    superseded: list[str] = []

    # A secret-like message is a remember attempt that must fail and be audited.
    if looks_sensitive(text):
        try:
            service.remember(tenant_id=tenant_id, user_id=user_id, type=MemoryType.profile, content=text)
        except SensitiveContentError as exc:
            rejected.append(str(exc))

    intents: list[MemoryIntent] = extract(text) if not rejected else []
    if rejected:
        steps.append(_step("extract", "Extract", "Secret-like content blocked before storage", "warn"))
    elif intents:
        labels = ", ".join(
            f"{i.kind} {i.type.value if i.type else ''}/{i.key or '-'}".strip() for i in intents
        )
        steps.append(_step("extract", "Extract", f"{len(intents)} intent(s): {labels}"))
    else:
        steps.append(_step("extract", "Extract", "No durable memory in this message", "skip"))

    # remember / forget
    if rejected:
        steps.append(_step("remember", "Remember", "Refused and audited. Nothing was stored.", "warn"))
    elif intents:
        done: list[str] = []
        for intent in intents:
            if intent.kind == "forget":
                if intent.content == "*":
                    deleted = service.forget(tenant_id=tenant_id, user_id=user_id, everything=True)
                elif intent.key:
                    deleted = service.forget(tenant_id=tenant_id, user_id=user_id, key=intent.key)
                else:
                    ids = _match_forget_ids(service, tenant_id, user_id, intent.content)
                    deleted = (
                        service.forget(tenant_id=tenant_id, user_id=user_id, ids=ids) if ids else 0
                    )
                forgotten += deleted
                done.append(f"forgot {deleted} item(s)")
            else:
                assert intent.type is not None
                old_ids = _superseded_for(service, tenant_id, user_id, intent.type, intent.key)
                try:
                    item = service.remember(
                        tenant_id=tenant_id,
                        user_id=user_id,
                        type=intent.type,
                        key=intent.key,
                        content=intent.content,
                    )
                except QuotaExceededError as exc:
                    # The per-user item cap blocked this write. Keep the turn alive.
                    limited.append(str(exc))
                    done.append(
                        f"not stored {intent.type.value}/{intent.key or '-'} (item limit reached)"
                    )
                    continue
                superseded.extend(old_ids)
                remembered.append(item)
                note = f"superseded {len(old_ids)} old value(s)" if old_ids else "new item"
                done.append(f"stored {item.type.value}/{item.key or '-'} ({note})")
        steps.append(
            _step("remember", "Remember", "; ".join(done), "warn" if limited else "ok")
        )
    else:
        steps.append(_step("remember", "Remember", "Nothing to write", "skip"))

    # recall
    hits = service.recall(tenant_id=tenant_id, user_id=user_id, query=text, limit=5)
    if hits:
        top = ", ".join(f"{h.item.type.value}/{h.item.key or '-'}" for h in hits[:3])
        steps.append(_step("recall", "Recall", f"{len(hits)} hit(s): {top}"))
    else:
        steps.append(_step("recall", "Recall", "No memory matched this message", "skip"))

    # knowledge (optional): passages from Azure AI Search with citations
    citations: list[KnowledgeCitation] = []
    if knowledge is not None:
        try:
            raw_hits = knowledge.search(text, top=3)
            citations = [KnowledgeCitation(**hit) for hit in raw_hits]
        except Exception as exc:  # knowledge is optional: keep the turn alive
            steps.append(
                _step(
                    "knowledge",
                    "Knowledge",
                    f"Knowledge search failed ({type(exc).__name__}). Continued with memory only",
                    "warn",
                )
            )
        else:
            if citations:
                titles = ", ".join(citation.title for citation in citations[:3])
                steps.append(
                    _step("knowledge", "Knowledge", f"{len(citations)} passage(s): {titles}")
                )
            else:
                steps.append(
                    _step("knowledge", "Knowledge", "No knowledge passage matched", "skip")
                )

    # answer
    answer_source = "deterministic"
    answer_model: str | None = None
    answer_detail = "Reply built from memory and recall results"
    if rejected:
        answer = (
            "I did not store that. The content looks like a secret "
            "(password, API key, or token). Nothing was saved."
        )
    elif forgotten:
        answer = f"Done. I forgot {forgotten} memory item(s)."
        if remembered:
            answer += f" I also saved {len(remembered)} new item(s)."
    elif remembered:
        parts = []
        for item in remembered:
            slot = f" '{item.key}'" if item.key else ""
            parts.append(f"{item.type.value}{slot}")
        answer = "Got it. I saved that as " + ", ".join(parts) + " memory."
        if superseded:
            answer += " The older value for the same slot is now superseded."
        if limited:
            answer += " Some items were not saved: the memory item limit was reached."
    elif limited:
        answer = "I could not save that: the memory item limit for this user is reached."
    elif hits or citations:
        parts: list[str] = []
        if hits:
            lines = [f"- {hit.item.content} (score {hit.score:.2f})" for hit in hits[:3]]
            parts.append("From memory:\n" + "\n".join(lines))
        if citations:
            sources = [
                f"- [{citation.title}] {citation.content}" for citation in citations[:3]
            ]
            parts.append("From knowledge:\n" + "\n".join(sources))
        answer = "\n\n".join(parts)
        if model is not None:
            try:
                answer = model.complete(build_messages(text, hits, citations))
                answer_source = "model"
                answer_model = getattr(model, "deployment", None)
                answer_detail = (
                    f"Reply written by the Foundry model '{answer_model}' from "
                    "recalled memory and knowledge"
                )
            except Exception as exc:  # model or network failure: stay useful
                answer_source = "model_fallback"
                answer_detail = (
                    f"Model call failed ({type(exc).__name__}). Used the deterministic reply"
                )
    else:
        answer = "I have no stored memory that matches this yet."

    steps.append(_step("answer", "Answer", answer_detail))

    return {
        "session_id": session_id,
        "answer": answer,
        "steps": steps,
        "remembered": remembered,
        "recalled": hits,
        "forgotten": forgotten,
        "rejected": rejected,
        "limited": limited,
        "answer_source": answer_source,
        "answer_model": answer_model,
        "citations": citations,
    }
