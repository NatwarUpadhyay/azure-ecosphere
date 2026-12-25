"""Unit tests for the memory lifecycle: remember, recall, forget, TTL, consolidate."""

from __future__ import annotations

import pytest

from app.models import MemoryStatus, MemoryType
from app.service import InvalidMemoryRequest, MemoryService, SensitiveContentError

TENANT = "contoso"
USER = "u_482"


def remember(service: MemoryService, **overrides):
    kwargs = dict(
        tenant_id=TENANT,
        user_id=USER,
        type=MemoryType.profile,
        key="answer_style",
        content="User prefers short answers.",
    )
    kwargs.update(overrides)
    return service.remember(**kwargs)


def recall(service: MemoryService, query: str = ""):
    return service.recall(tenant_id=TENANT, user_id=USER, query=query)


def test_recall_finds_a_fact_in_a_new_session_without_chat_history(service):
    remember(service, key="currency", content="User prefers EUR currency.")
    hits = recall(service, "Which currency should I use?")
    assert hits
    assert hits[0].item.key == "currency"
    assert hits[0].score > 0


def test_profile_is_recalled_by_default(service):
    remember(service, key="currency", content="User prefers EUR currency.")
    hits = recall(service, "totally unrelated topic")
    assert any(hit.item.key == "currency" for hit in hits)


def test_new_value_for_same_key_supersedes_the_old_value(service):
    old = remember(service, key="currency", content="User prefers EUR currency.")
    new = remember(service, key="currency", content="User prefers USD currency.")

    hits = recall(service, "currency")
    assert [hit.item.key for hit in hits] == ["currency"]
    assert hits[0].item.id == new.id
    assert "EUR" not in hits[0].item.content

    stored = {
        item.id: item
        for item in service.list_items(
            tenant_id=TENANT, user_id=USER, include_inactive=True
        )
    }
    assert stored[old.id].status == MemoryStatus.superseded
    assert stored[old.id].superseded_by == new.id


def test_forget_by_key_removes_the_memory_from_recall(service):
    remember(service, key="currency", content="User prefers EUR currency.")
    assert service.forget(tenant_id=TENANT, user_id=USER, key="currency") == 1
    assert recall(service, "currency") == []


def test_forget_everything_deletes_all_active_items(service):
    remember(service, key="a", content="fact a")
    remember(service, key="b", content="fact b")
    assert service.forget(tenant_id=TENANT, user_id=USER, everything=True) == 2
    assert service.list_items(tenant_id=TENANT, user_id=USER) == []


def test_forget_requires_a_selector(service):
    with pytest.raises(InvalidMemoryRequest):
        service.forget(tenant_id=TENANT, user_id=USER)


def test_ttl_uses_the_policy_default_per_type(service):
    session = remember(service, type=MemoryType.session, key="s", content="temporary")
    procedure = remember(service, type=MemoryType.procedure, key="p", content="steps")
    assert session.expires_at is not None
    assert (session.expires_at - session.created_at).days == 1
    assert procedure.expires_at is None


def test_expired_items_leave_recall_and_sweep_marks_them(service, clock):
    remember(service, type=MemoryType.episode, key="promo", content="Promo code SPRING50.", ttl_days=2)
    clock.advance(days=3)

    assert recall(service, "promo code") == []
    assert service.sweep_expired(tenant_id=TENANT) == 1

    stored = service.list_items(tenant_id=TENANT, user_id=USER, include_inactive=True)
    assert stored[0].status == MemoryStatus.expired


def test_secret_like_content_is_refused_and_audited(service):
    with pytest.raises(SensitiveContentError):
        remember(service, content="password=hunter2")
    assert service.list_items(tenant_id=TENANT, user_id=USER) == []
    assert any(event["event"] == "memory.remember.rejected" for event in service.audit.events)


def test_tenants_and_users_are_isolated(service):
    remember(service, key="currency", content="User prefers EUR currency.")
    assert service.recall(tenant_id=TENANT, user_id="someone_else", query="currency") == []
    assert service.recall(tenant_id="fabrikam", user_id=USER, query="currency") == []


def test_recall_updates_usage_counters(service):
    remember(service, key="currency", content="User prefers EUR currency.")
    recall(service, "currency")
    item = service.list_items(tenant_id=TENANT, user_id=USER)[0]
    assert item.use_count == 1
    assert item.last_used_at is not None


def test_consolidate_merges_duplicates_and_keeps_the_newest(service, clock):
    first = remember(service, type=MemoryType.episode, key="ticket", content="Old ticket note.")
    clock.advance(days=1)
    second = remember(service, type=MemoryType.episode, key="ticket", content="Newer ticket note.")

    # Simulate a duplicate created outside the normal supersede path.
    duplicate = service._store.get(TENANT, second.id)
    duplicate.id = "mem_duplicate"
    duplicate.status = MemoryStatus.active
    duplicate.updated_at = first.created_at
    service._store.put(duplicate)

    stats = service.consolidate(tenant_id=TENANT, user_id=USER)
    assert stats["merged"] == 1
    active = service.list_items(tenant_id=TENANT, user_id=USER)
    assert [item.content for item in active] == ["Newer ticket note."]


def test_consolidate_expires_stale_items(service, clock):
    remember(service, type=MemoryType.episode, key="promo", content="Promo.", ttl_days=1)
    clock.advance(days=2)
    stats = service.consolidate(tenant_id=TENANT, user_id=USER)
    assert stats == {"expired": 1, "merged": 0, "remaining": 0}
