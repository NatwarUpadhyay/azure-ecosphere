"""Ecosphere memory service: remember, recall, forget, sweep, consolidate.

The service is storage-agnostic through the MemoryStore protocol. The local
InMemoryStore gives tests and the console a zero-setup mode. In Azure, set
ECOSPHERE_STORE=cosmos to use CosmosMemoryStore.

Design notes (see docs/memory-design.md for sources):
- One active item per (type, key) for a user. A new write supersedes the old.
- TTL comes from the request or from retention policy.
- Content that looks like a secret is refused and audited.
- Recall scores by keyword overlap, entity match, confidence, recency, and use.
- Forgetting marks items deleted and writes an audit event.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Iterable

from .audit import AuditLog
from .context_packet import (
    DEFAULT_BUDGET_TOKENS,
    MAX_KNOWLEDGE_PASSAGES,
    MAX_MEMORY_ITEMS,
    build_context_packet,
)
from .embeddings import (
    EmbeddingError,
    EmbeddingModel,
    cosine_similarity,
    deterministic_embedding,
)
from .models import MemoryItem, MemoryStatus, MemoryType, RecallHit
from .planner import PlanRequestError, build_plan
from .policies import default_ttl_days
from .store import MemoryStore
from .telemetry import Telemetry

Clock = Callable[[], datetime]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


# --- Sensitive content guard -------------------------------------------------

_SECRET_PATTERNS = (
    re.compile(r"(?i)\b(password|passwd|pwd)\s*[:=]"),
    re.compile(r"(?i)\b(api[_-]?key|secret|client[_-]?secret)\s*[:=]"),
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{16,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)


def looks_sensitive(text: str) -> bool:
    """Return True when text looks like a credential and must not be stored."""
    return any(pattern.search(text) for pattern in _SECRET_PATTERNS)


# --- Tokenization and scoring ------------------------------------------------

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    {
        "a", "an", "the", "and", "or", "of", "to", "in", "on", "for", "is", "are",
        "was", "were", "be", "been", "it", "this", "that", "with", "as", "at",
        "by", "from", "i", "my", "me", "we", "you", "your", "do", "does", "did",
        "should", "what", "which", "how", "when", "where", "who", "please",
        "user", "users", "can", "could", "will", "would", "have", "has", "had",
        "not", "no", "but", "if", "then", "so", "about", "am", "any",
    }
)


def tokenize(text: str) -> list[str]:
    """Lowercase word tokens, minus stopwords and one-letter tokens."""
    return [
        token
        for token in _TOKEN_RE.findall((text or "").lower())
        if token not in _STOPWORDS and len(token) > 1
    ]


class SensitiveContentError(ValueError):
    """Raised when content looks like a secret and must not be stored."""


class InvalidMemoryRequest(ValueError):
    """Raised when a memory request is missing required fields."""


class QuotaExceededError(ValueError):
    """Raised when a tenant or user limit blocks the request."""


class MemoryService:
    """Core memory operations for one store."""

    def __init__(
        self,
        store: MemoryStore,
        *,
        clock: Clock | None = None,
        audit: AuditLog | None = None,
        telemetry: Telemetry | None = None,
        embedder: EmbeddingModel | None = None,
    ) -> None:
        self._store = store
        self._now = clock or _utc_now
        self._audit = audit or AuditLog()
        self.telemetry = telemetry or Telemetry(clock=self._now)
        self._embedder = embedder

    @property
    def audit(self) -> AuditLog:
        return self._audit

    # -- write ---------------------------------------------------------------

    def remember(
        self,
        *,
        tenant_id: str,
        user_id: str,
        type: MemoryType | str,
        content: str,
        key: str | None = None,
        entities: Iterable[str] | None = None,
        confidence: float = 0.8,
        ttl_days: int | None = None,
        source_turn_id: str | None = None,
    ) -> MemoryItem:
        """Store a memory item. A same-type, same-key item is superseded."""
        if not tenant_id or not user_id:
            raise InvalidMemoryRequest("tenant_id and user_id are required")
        content = (content or "").strip()
        if not content:
            raise InvalidMemoryRequest("content must not be empty")
        if looks_sensitive(content):
            self._audit.record(
                "memory.remember.rejected",
                tenant_id=tenant_id,
                user_id=user_id,
                reason="sensitive_content",
            )
            self.telemetry.count(
                "secret_refusals", tenant_id=tenant_id, user_id=user_id
            )
            raise SensitiveContentError("content looks sensitive and was not stored")

        memory_type = MemoryType(type) if isinstance(type, str) else type
        now = self._now()

        # Per-user item cap: allow a same-key write (it supersedes the old item).
        cap = self.telemetry.limits.max_items_per_user
        if cap > 0:
            active = [
                old
                for old in self._store.list_for_user(tenant_id, user_id)
                if old.status == MemoryStatus.active
            ]
            supersedes = bool(key) and any(
                old.type == memory_type and old.key == key for old in active
            )
            if not supersedes and len(self._active(active, now)) >= cap:
                self._audit.record(
                    "memory.remember.quota_exceeded",
                    tenant_id=tenant_id,
                    user_id=user_id,
                    limit=cap,
                )
                self.telemetry.count(
                    "quota_rejections", tenant_id=tenant_id, user_id=user_id
                )
                raise QuotaExceededError(
                    f"memory item limit reached ({cap} active items per user)"
                )

        new_id = "mem_" + uuid.uuid4().hex[:20]

        superseded: list[str] = []
        if key:
            for old in self._store.list_for_user(tenant_id, user_id):
                if (
                    old.status == MemoryStatus.active
                    and old.type == memory_type
                    and old.key == key
                ):
                    old.status = MemoryStatus.superseded
                    old.superseded_by = new_id
                    old.updated_at = now
                    self._store.put(old)
                    superseded.append(old.id)

        ttl = default_ttl_days(memory_type) if ttl_days is None else ttl_days
        expires_at = now + timedelta(days=ttl) if ttl is not None else None

        content_vector: list[float] | None = None
        if self._embedder is not None:
            try:
                content_vector = self._embedder.embed(content)
                self.telemetry.count("embeddings", tenant_id=tenant_id, user_id=user_id)
            except Exception as exc:  # embedding is optional: keep the memory
                self._audit.record(
                    "memory.embedding.failed",
                    tenant_id=tenant_id,
                    user_id=user_id,
                    error=exc.__class__.__name__,
                )

        item = MemoryItem(
            id=new_id,
            tenant_id=tenant_id,
            user_id=user_id,
            type=memory_type,
            key=key,
            content=content,
            entities=[e.strip().lower() for e in (entities or []) if e.strip()],
            confidence=confidence,
            status=MemoryStatus.active,
            source_turn_id=source_turn_id,
            created_at=now,
            updated_at=now,
            expires_at=expires_at,
            content_vector=content_vector,
        )
        self._store.put(item)
        self._audit.record(
            "memory.remember",
            tenant_id=tenant_id,
            user_id=user_id,
            item_id=item.id,
            type=memory_type.value,
            key=key,
            ttl_days=ttl,
            superseded=superseded,
        )
        self.telemetry.count("remembers", tenant_id=tenant_id, user_id=user_id)
        return item

    # -- read ----------------------------------------------------------------

    def recall(
        self,
        *,
        tenant_id: str,
        user_id: str,
        query: str = "",
        types: Iterable[MemoryType | str] | None = None,
        limit: int = 5,
        consume: bool = True,
    ) -> list[RecallHit]:
        """Return the most relevant active memories for a turn.

        Pass ``consume=False`` for a preview (for example a context packet):
        scores stay the same, but use counts, audit, and telemetry do not change.
        """
        now = self._now()
        query_tokens = set(tokenize(query)) if query else set()
        query_vector = self._query_vector(query) if query else []
        allowed = (
            {t if isinstance(t, MemoryType) else MemoryType(t) for t in types}
            if types
            else None
        )

        # With a model embedder, ask the store for vector-search candidates
        # (Cosmos VectorDistance or the local cosine helper). Profile memory and
        # items without a stored vector are added back so nothing is lost.
        source_items: list[MemoryItem] | None = None
        if query and query_vector and self._embedder is not None:
            candidate_limit = max(limit * 4, 25)
            try:
                candidates = self._store.search_vector(
                    tenant_id, user_id, query_vector, candidate_limit
                )
            except Exception as exc:  # vector search is an optimisation
                self._audit.record(
                    "memory.recall.vector_failed",
                    tenant_id=tenant_id,
                    user_id=user_id,
                    error=exc.__class__.__name__,
                )
                candidates = None
            if candidates is not None:
                seen = {item.id for item in candidates}
                extras = [
                    item
                    for item in self._store.list_for_user(tenant_id, user_id)
                    if item.id not in seen
                    and (item.type == MemoryType.profile or not item.content_vector)
                ]
                source_items = candidates + extras

        if source_items is None:
            source_items = self._store.list_for_user(tenant_id, user_id)

        hits: list[RecallHit] = []
        for item in self._active(source_items, now):
            if allowed is not None and item.type not in allowed:
                continue
            hits.append(
                RecallHit(item=item, score=self._score(item, query_tokens, query_vector, now))
            )

        hits.sort(key=lambda hit: (hit.score, hit.item.updated_at), reverse=True)
        hits = hits[:limit]

        if consume:
            for hit in hits:
                hit.item.last_used_at = now
                hit.item.use_count += 1
                self._store.put(hit.item)

            self._audit.record(
                "memory.recall",
                tenant_id=tenant_id,
                user_id=user_id,
                query=query,
                returned=[hit.item.id for hit in hits],
            )
            self.telemetry.count("recalls", tenant_id=tenant_id, user_id=user_id)
        return hits

    def list_items(
        self,
        *,
        tenant_id: str,
        user_id: str,
        include_inactive: bool = False,
    ) -> list[MemoryItem]:
        """List memories for a user. Active, unexpired items by default."""
        now = self._now()
        items = self._store.list_for_user(tenant_id, user_id)
        if not include_inactive:
            items = self._active(items, now)
        return sorted(items, key=lambda item: item.updated_at, reverse=True)

    # -- delete --------------------------------------------------------------

    def forget(
        self,
        *,
        tenant_id: str,
        user_id: str,
        ids: Iterable[str] | None = None,
        key: str | None = None,
        everything: bool = False,
    ) -> int:
        """Mark matching active memories as deleted. Returns the count."""
        id_set = set(ids or [])
        if not id_set and not key and not everything:
            raise InvalidMemoryRequest("pass ids, key, or everything=true")

        now = self._now()
        deleted = 0
        for item in self._store.list_for_user(tenant_id, user_id):
            if item.status != MemoryStatus.active:
                continue
            matched = (
                everything
                or (bool(id_set) and item.id in id_set)
                or (key is not None and item.key == key)
            )
            if matched:
                item.status = MemoryStatus.deleted
                item.updated_at = now
                self._store.put(item)
                deleted += 1

        self._audit.record(
            "memory.forget",
            tenant_id=tenant_id,
            user_id=user_id,
            ids=sorted(id_set) or None,
            key=key,
            everything=everything,
            deleted=deleted,
        )
        if deleted:
            self.telemetry.count(
                "forgotten", tenant_id=tenant_id, user_id=user_id, n=deleted
            )
        return deleted

    # -- review --------------------------------------------------------------

    def review(
        self,
        *,
        tenant_id: str,
        user_id: str,
        item_id: str,
        decision: str,
    ) -> MemoryItem:
        """Human approval loop for a memory item (for example a procedure).

        approve: keep the item active and mark review_status approved.
        reject: mark review_status rejected and status deleted so recall skips it.
        """
        if decision not in ("approve", "reject"):
            raise InvalidMemoryRequest("decision must be approve or reject")
        item = self._store.get(tenant_id, item_id)
        if item is None or item.user_id != user_id:
            raise InvalidMemoryRequest("memory item not found")
        now = self._now()
        item.review_status = "approved" if decision == "approve" else "rejected"
        if decision == "reject" and item.status == MemoryStatus.active:
            item.status = MemoryStatus.deleted
        item.updated_at = now
        self._store.put(item)
        self._audit.record(
            "memory.review",
            tenant_id=tenant_id,
            user_id=user_id,
            item_id=item_id,
            decision=decision,
        )
        self.telemetry.count("reviews", tenant_id=tenant_id, user_id=user_id)
        return item

    # -- maintenance ---------------------------------------------------------

    def purge(self, *, tenant_id: str | None = None, retention_days: int = 30) -> int:
        """Hard-delete inactive items older than the retention window.

        Deleted, superseded, and expired items stay for audit and export until
        then. Deletion is permanent, so this endpoint needs the admin token.
        """
        retention_days = max(0, retention_days)
        cutoff = self._now() - timedelta(days=retention_days)
        purged = 0
        for item in self._store.list_all(tenant_id):
            if item.status == MemoryStatus.active:
                continue
            if item.updated_at <= cutoff:
                self._store.delete(item.tenant_id, item.id)
                purged += 1
        self._audit.record(
            "memory.purge",
            tenant_id=tenant_id,
            retention_days=retention_days,
            purged=purged,
        )
        self.telemetry.count("purges", tenant_id=tenant_id, n=purged or 1)
        return purged

    def sweep_expired(self, tenant_id: str | None = None) -> int:
        """Mark active items past their expiry as expired. Returns the count."""
        now = self._now()
        expired = 0
        for item in self._store.list_all(tenant_id):
            if (
                item.status == MemoryStatus.active
                and item.expires_at is not None
                and item.expires_at <= now
            ):
                item.status = MemoryStatus.expired
                item.updated_at = now
                self._store.put(item)
                expired += 1
        self._audit.record("memory.sweep", tenant_id=tenant_id, expired=expired)
        return expired

    def consolidate(self, *, tenant_id: str, user_id: str) -> dict[str, int]:
        """Expire stale items and merge duplicate keyed items for one user.

        Keeps the newest active item per (type, key). Others are superseded.
        """
        now = self._now()
        expired = 0
        active: list[MemoryItem] = []
        for item in self._store.list_for_user(tenant_id, user_id):
            if item.status != MemoryStatus.active:
                continue
            if item.expires_at is not None and item.expires_at <= now:
                item.status = MemoryStatus.expired
                item.updated_at = now
                self._store.put(item)
                expired += 1
            else:
                active.append(item)

        groups: dict[tuple[MemoryType, str], list[MemoryItem]] = {}
        for item in active:
            if item.key:
                groups.setdefault((item.type, item.key), []).append(item)

        merged = 0
        for group in groups.values():
            if len(group) < 2:
                continue
            group.sort(key=lambda item: item.updated_at, reverse=True)
            keeper = group[0]
            for duplicate in group[1:]:
                duplicate.status = MemoryStatus.superseded
                duplicate.superseded_by = keeper.id
                duplicate.updated_at = now
                self._store.put(duplicate)
                merged += 1

        remaining = len(active) - merged
        stats = {"expired": expired, "merged": merged, "remaining": remaining}
        self._audit.record(
            "memory.consolidate",
            tenant_id=tenant_id,
            user_id=user_id,
            **stats,
        )
        return stats

    # -- helpers -------------------------------------------------------------

    def _query_vector(self, query: str) -> list[float]:
        if self._embedder is not None:
            try:
                return self._embedder.embed(query)
            except EmbeddingError:
                pass
            except Exception:
                pass
        return deterministic_embedding(query)

    # -- context engineering --------------------------------------------------

    def preview_context(
        self,
        *,
        tenant_id: str,
        user_id: str,
        message: str,
        knowledge: Any = None,
        budget_tokens: int | None = None,
    ) -> dict:
        """Build the context packet for one message. No model call, no memory write.

        Retrieval runs read-only (``consume=False``); the preview itself is audited.
        """
        text = (message or "").strip()
        if not text:
            raise InvalidMemoryRequest("message must not be empty")
        if looks_sensitive(text):
            self._audit.record("memory.context.rejected", tenant_id=tenant_id, user_id=user_id, reason="secret")
            raise SensitiveContentError("The message looks like it contains a secret. Remove it and try again.")

        hits = self.recall(
            tenant_id=tenant_id,
            user_id=user_id,
            query=text,
            limit=MAX_MEMORY_ITEMS,
            consume=False,
        )
        citations: list[dict] = []
        knowledge_error: str | None = None
        if knowledge is not None:
            try:
                raw_hits = knowledge.search(text, top=MAX_KNOWLEDGE_PASSAGES)
            except Exception as exc:  # knowledge is optional: keep the preview useful
                knowledge_error = type(exc).__name__
            else:
                citations = [
                    {
                        "id": str(hit.get("id", "")),
                        "title": str(hit.get("title", "")),
                        "content": str(hit.get("content", "")),
                    }
                    for hit in raw_hits
                ]

        packet = build_context_packet(
            message=text,
            hits=[
                {
                    "id": hit.item.id,
                    "type": hit.item.type.value,
                    "key": hit.item.key,
                    "content": hit.item.content,
                    "score": hit.score,
                }
                for hit in hits
            ],
            citations=citations,
            knowledge_configured=knowledge is not None,
            knowledge_error=knowledge_error,
            budget_tokens=budget_tokens or DEFAULT_BUDGET_TOKENS,
        )
        self._audit.record(
            "memory.context.preview",
            tenant_id=tenant_id,
            user_id=user_id,
            context_hash=packet["context_hash"],
            memory_included=packet["counts"]["memory_included"],
            memory_dropped=packet["counts"]["memory_dropped"],
            used_tokens=packet["token_budget"]["used_tokens"],
        )
        self.telemetry.count("context_previews", tenant_id=tenant_id, user_id=user_id)
        return packet

    # -- intent-to-cloud planner ----------------------------------------------

    def plan_cloud(self, *, tenant_id: str, user_id: str, request: str) -> dict:
        """Build a deployment plan from a plain-English requirement and audit it."""
        text = (request or "").strip()
        if looks_sensitive(text):
            self._audit.record("cloud.plan.rejected", tenant_id=tenant_id, user_id=user_id, reason="secret")
            raise SensitiveContentError("The request looks like it contains a secret. Remove it and try again.")
        try:
            plan = build_plan(text)
        except PlanRequestError as exc:
            reason = "unsafe_instruction" if "instruction" in str(exc).lower() else "invalid_request"
            self._audit.record("cloud.plan.rejected", tenant_id=tenant_id, user_id=user_id, reason=reason)
            raise
        self._audit.record(
            "cloud.plan.created",
            tenant_id=tenant_id,
            user_id=user_id,
            plan_id=plan["id"],
            plan_hash=plan["plan_hash"],
        )
        self.telemetry.count("plans_created", tenant_id=tenant_id, user_id=user_id)
        return plan

    def approve_plan(
        self,
        *,
        tenant_id: str,
        user_id: str,
        plan_hash: str,
        approver: str,
        decision: str,
        reason: str = "",
    ) -> dict:
        """Record a human approval or rejection for a plan hash (separation of duties)."""
        approver = (approver or "").strip()
        reason = (reason or "").strip()
        if not approver:
            raise InvalidMemoryRequest("approver is required")
        if approver == user_id:
            self._audit.record(
                "cloud.plan.approval_denied",
                tenant_id=tenant_id,
                user_id=user_id,
                plan_hash=plan_hash,
                approver=approver,
                reason="separation_of_duties",
            )
            raise InvalidMemoryRequest("The approver must be a different user than the requester (separation of duties).")
        if decision not in ("approve", "reject"):
            raise InvalidMemoryRequest("decision must be approve or reject")
        event = "cloud.plan.approved" if decision == "approve" else "cloud.plan.rejected"
        self._audit.record(
            event,
            tenant_id=tenant_id,
            user_id=user_id,
            plan_hash=plan_hash,
            approver=approver,
            decision=decision,
            reason=reason,
        )
        self.telemetry.count("plan_decisions", tenant_id=tenant_id, user_id=user_id)
        chain = self._audit.verify(tenant_id=tenant_id, user_id=user_id)
        return {
            "plan_hash": plan_hash,
            "decision": decision,
            "status": "approved" if decision == "approve" else "rejected",
            "approver": approver,
            "requester": user_id,
            "reason": reason,
            "recorded_at": self._now().isoformat(),
            "audit_chain_head": chain["head"],
            "audit_chain_valid": chain["valid"],
            "note": "Approval is an audit event in the tenant and user hash chain. No deployment runs from Ecosphere.",
        }

    @staticmethod
    def _active(items: Iterable[MemoryItem], now: datetime) -> list[MemoryItem]:
        return [
            item
            for item in items
            if item.status == MemoryStatus.active
            and (item.expires_at is None or item.expires_at > now)
        ]

    @staticmethod
    def _score(
        item: MemoryItem,
        query_tokens: set[str],
        query_vector: list[float],
        now: datetime,
    ) -> float:
        item_tokens = set(tokenize(item.content)) | set(tokenize(item.key or ""))
        for entity in item.entities:
            item_tokens |= set(tokenize(entity))

        overlap = len(query_tokens & item_tokens)
        keyword_score = (overlap / max(1, len(query_tokens))) if query_tokens else 0.0

        # Semantic score: stored content_vector when present, else the
        # deterministic local embedding of the content.
        item_vector = item.content_vector or deterministic_embedding(item.content)
        semantic_score = max(0.0, cosine_similarity(query_vector, item_vector))

        score = 0.12 + 0.33 * keyword_score + 0.22 * semantic_score
        if item.type == MemoryType.profile:
            score += 0.15  # profile context is retrieved by default
        if item.entities and (query_tokens & {entity.lower() for entity in item.entities}):
            score += 0.10
        score += 0.10 * item.confidence

        age_days = max(0.0, (now - item.updated_at).total_seconds() / 86400.0)
        score += 0.10 * (0.5 ** (age_days / 30.0))
        score += min(0.05, item.use_count * 0.01)
        return round(score, 4)
