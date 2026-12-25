"""Memory store protocol and the local in-memory adapter."""

from __future__ import annotations

import threading
from typing import Protocol

from .embeddings import cosine_similarity
from .models import MemoryItem, MemoryStatus


class MemoryStore(Protocol):
    """Storage boundary for memory items.

    Phase 1 ships InMemoryStore (local) and CosmosMemoryStore (Azure).
    A Foundry Agent Service memory store adapter plugs in behind the same
    interface in a later phase.
    """

    def put(self, item: MemoryItem) -> None: ...

    def get(self, tenant_id: str, item_id: str) -> MemoryItem | None: ...

    def delete(self, tenant_id: str, item_id: str) -> None: ...

    def list_for_user(self, tenant_id: str, user_id: str) -> list[MemoryItem]: ...

    def search_vector(
        self,
        tenant_id: str,
        user_id: str,
        vector: list[float],
        limit: int = 25,
    ) -> list[MemoryItem]: ...

    def list_all(self, tenant_id: str | None = None) -> list[MemoryItem]: ...


class InMemoryStore:
    """Local-dev store. Data lives for the life of the process.

    Items are copied on the way in and out so callers cannot mutate stored
    state by accident.
    """

    def __init__(self) -> None:
        self._items: dict[tuple[str, str], MemoryItem] = {}
        self._lock = threading.RLock()

    def put(self, item: MemoryItem) -> None:
        with self._lock:
            self._items[(item.tenant_id, item.id)] = item.model_copy(deep=True)

    def get(self, tenant_id: str, item_id: str) -> MemoryItem | None:
        with self._lock:
            item = self._items.get((tenant_id, item_id))
            return item.model_copy(deep=True) if item is not None else None

    def delete(self, tenant_id: str, item_id: str) -> None:
        with self._lock:
            self._items.pop((tenant_id, item_id), None)

    def list_for_user(self, tenant_id: str, user_id: str) -> list[MemoryItem]:
        with self._lock:
            return [
                item.model_copy(deep=True)
                for item in self._items.values()
                if item.tenant_id == tenant_id and item.user_id == user_id
            ]

    def search_vector(
        self,
        tenant_id: str,
        user_id: str,
        vector: list[float],
        limit: int = 25,
    ) -> list[MemoryItem]:
        """Cosine ranking of the user's active items that have a stored vector."""
        with self._lock:
            items = [
                item.model_copy(deep=True)
                for item in self._items.values()
                if item.tenant_id == tenant_id
                and item.user_id == user_id
                and item.status == MemoryStatus.active
                and item.content_vector
            ]
        ranked = sorted(
            items,
            key=lambda item: cosine_similarity(vector, item.content_vector or []),
            reverse=True,
        )
        return ranked[: max(1, int(limit))]

    def list_all(self, tenant_id: str | None = None) -> list[MemoryItem]:
        with self._lock:
            return [
                item.model_copy(deep=True)
                for item in self._items.values()
                if tenant_id is None or item.tenant_id == tenant_id
            ]
