"""Audit events for memory operations.

Every memory read, write, and delete is recorded. In local mode events go to
the process log and an in-memory list. In Azure they are shipped to Log
Analytics by the platform log pipeline.
"""

from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from typing import Any

from .audit_chain import GENESIS, compute_hash, verify_chain


class AuditLog:
    """Append-only audit log with a per-tenant/user hash chain."""

    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []
        self._heads: dict[tuple[Any, Any], str] = {}
        self._logger = logging.getLogger("ecosphere.audit")
        # Parallel workers (agent fan-out) can record events at the same time.
        self._lock = threading.RLock()

    def record(self, event: str, **fields: Any) -> dict[str, Any]:
        with self._lock:
            entry: dict[str, Any] = {
                "event": event,
                "at": datetime.now(timezone.utc).isoformat(),
                **fields,
            }
            scope = (entry.get("tenant_id"), entry.get("user_id"))
            prev = self._heads.get(scope, GENESIS)
            entry["prev_hash"] = prev
            entry["hash"] = compute_hash(prev, entry)
            self._heads[scope] = entry["hash"]
            self._events.append(entry)
        self._logger.info(json.dumps(entry, default=str))
        return entry

    def verify(self, *, tenant_id: str, user_id: str) -> dict[str, Any]:
        """Verify the hash chain of the events recorded for one tenant and user."""
        with self._lock:
            events = [
                event
                for event in self._events
                if event.get("tenant_id") == tenant_id and event.get("user_id") == user_id
            ]
        result = verify_chain(events)
        result["scope"] = {"tenant_id": tenant_id, "user_id": user_id}
        return result

    @property
    def events(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._events)

    def recent(
        self,
        *,
        tenant_id: str | None = None,
        user_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Return the newest events first, filtered by tenant and user."""
        rows = [
            event
            for event in self._events
            if (tenant_id is None or event.get("tenant_id") in (None, tenant_id))
            and (user_id is None or event.get("user_id") in (None, user_id))
        ]
        return list(reversed(rows))[:limit]
