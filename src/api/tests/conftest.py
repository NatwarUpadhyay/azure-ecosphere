"""Shared test fixtures: a fake clock and a memory service on the local store."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.service import MemoryService
from app.store import InMemoryStore


class FakeClock:
    """Deterministic clock for TTL and recency tests."""

    def __init__(self) -> None:
        self.value = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.value

    def advance(self, **kwargs) -> None:
        self.value += timedelta(**kwargs)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def service(clock: FakeClock) -> MemoryService:
    return MemoryService(InMemoryStore(), clock=clock)
