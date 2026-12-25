"""Audit events for memory operations.

Every memory read, write, and delete is recorded. In local mode events go to
the process log and an in-memory list. In Azure they are shipped to Log
Analytics by the platform log pipeline.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any


class AuditLog:
    """Small append-only audit log for memory events."""

    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []
        self._logger = logging.getLogger("ecosphere.audit")

    def record(self, event: str, **fields: Any) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "event": event,
            "at": datetime.now(timezone.utc).isoformat(),
            **fields,
        }
        self._events.append(entry)
        self._logger.info(json.dumps(entry, default=str))
        return entry

    @property
    def events(self) -> list[dict[str, Any]]:
        return list(self._events)
