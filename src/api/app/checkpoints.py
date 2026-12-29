"""Run checkpoints for the multi-agent team.

A checkpoint is a JSON-safe snapshot of one run after each hop: the route, the
agent steps, the handoff records, the saved worker state (memory turn summary,
context packet, plan), and the final result when the run is complete.

Two stores are included:
- InMemoryCheckpointStore: default local mode. Survives a failed run in the same
  process, not a process restart.
- FileCheckpointStore: one JSON file per run in a directory. Set
  ECOSPHERE_CHECKPOINT_DIR to keep checkpoints across API restarts.

Checkpoints are scoped by tenant and user: a run id alone cannot load another
user's run. This is local resume support, not a distributed durable workflow.
"""

from __future__ import annotations

import copy
import json
import re
import threading
from pathlib import Path
from typing import Any

CHECKPOINT_VERSION = "1"
MAX_CHECKPOINTS_PER_USER = 50
_RUN_ID_RE = re.compile(r"^run_[0-9a-f]{8,32}$")


class CheckpointNotFound(LookupError):
    """Raised when a run checkpoint is missing or belongs to another user."""


def _clean(data: Any) -> Any:
    """Return a JSON-safe deep copy; raises TypeError when data is not serializable."""
    return json.loads(json.dumps(data))


class InMemoryCheckpointStore:
    """Process-local checkpoint store. The default when no directory is set."""

    def __init__(self, *, max_per_user: int = MAX_CHECKPOINTS_PER_USER) -> None:
        self._lock = threading.RLock()
        self._items: dict[tuple[str, str, str], dict[str, Any]] = {}
        self._max_per_user = max(1, max_per_user)

    def save(self, checkpoint: dict[str, Any]) -> None:
        """Save a checkpoint, replacing an earlier snapshot of the same run."""
        clean = _clean(checkpoint)
        key = (clean["tenant_id"], clean["user_id"], clean["run_id"])
        with self._lock:
            self._items[key] = clean
            mine = [
                (item["saved_at"], item_key)
                for item_key, item in self._items.items()
                if item_key[:2] == key[:2]
            ]
            if len(mine) > self._max_per_user:
                mine.sort()
                for _, old_key in mine[: len(mine) - self._max_per_user]:
                    self._items.pop(old_key, None)

    def load(self, *, run_id: str, tenant_id: str, user_id: str) -> dict[str, Any] | None:
        with self._lock:
            item = self._items.get((tenant_id, user_id, run_id))
            return copy.deepcopy(item) if item is not None else None

    def list(self, *, tenant_id: str, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
        with self._lock:
            rows = [
                copy.deepcopy(item)
                for key, item in self._items.items()
                if key[:2] == (tenant_id, user_id)
            ]
        rows.sort(key=lambda item: item.get("saved_at", ""), reverse=True)
        return rows[: max(1, limit)]


class FileCheckpointStore(InMemoryCheckpointStore):
    """File checkpoint store: one JSON file per run in a directory."""

    def __init__(self, directory: str | Path, *, max_per_user: int = MAX_CHECKPOINTS_PER_USER) -> None:
        super().__init__(max_per_user=max_per_user)
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def _path(self, run_id: str) -> Path | None:
        if not _RUN_ID_RE.fullmatch(run_id or ""):
            return None
        return self.directory / f"{run_id}.json"

    def save(self, checkpoint: dict[str, Any]) -> None:
        clean = _clean(checkpoint)
        path = self._path(clean["run_id"])
        if path is None:
            raise ValueError(f"Invalid run id: {clean.get('run_id')!r}")
        with self._lock:
            super().save(clean)
            temp = path.with_suffix(".json.tmp")
            temp.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
            temp.replace(path)

    def load(self, *, run_id: str, tenant_id: str, user_id: str) -> dict[str, Any] | None:
        path = self._path(run_id)
        if path is None or not path.exists():
            return None
        with self._lock:
            try:
                item = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
            if item.get("tenant_id") != tenant_id or item.get("user_id") != user_id:
                return None
            return item

    def list(self, *, tenant_id: str, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        with self._lock:
            for path in sorted(self.directory.glob("run_*.json")):
                try:
                    item = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if item.get("tenant_id") == tenant_id and item.get("user_id") == user_id:
                    rows.append(item)
        rows.sort(key=lambda item: item.get("saved_at", ""), reverse=True)
        return rows[: max(1, limit)]


def build_checkpoint_store(directory: str = "") -> InMemoryCheckpointStore:
    """Return a file store when a directory is set, else the in-memory store."""
    if directory:
        return FileCheckpointStore(directory)
    return InMemoryCheckpointStore()
