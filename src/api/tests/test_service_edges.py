"""Edge-case tests for the memory service, the harness turn, and the extractor."""

from __future__ import annotations

import pytest

from app.extraction import extract, guess_slot, slug_key
from app.harness import run_turn
from app.models import MemoryStatus, MemoryType
from app.service import (
    InvalidMemoryRequest,
    MemoryService,
    SensitiveContentError,
    looks_sensitive,
)
from app.store import InMemoryStore
from app.telemetry import Limits, Telemetry
from conftest import FakeClock

TENANT = "contoso"
USER = "u_482"


def make_service(clock: FakeClock, store: InMemoryStore | None = None, *, embedder=None, **limits):
    telemetry = Telemetry(clock=clock, limits=Limits(**limits)) if limits else Telemetry(clock=clock)
    return MemoryService(store or InMemoryStore(), clock=clock, telemetry=telemetry, embedder=embedder)


# --- remember validation and lifecycle -------------------------------------


def test_remember_requires_tenant_user_and_content(service):
    with pytest.raises(InvalidMemoryRequest, match="tenant_id and user_id"):
        service.remember(tenant_id="", user_id=USER, type=MemoryType.profile, content="Some fact.")
    with pytest.raises(InvalidMemoryRequest, match="content must not be empty"):
        service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="   ")


def test_remember_normalizes_entities_and_uses_custom_ttl(clock, service):
    item = service.remember(
        tenant_id=TENANT,
        user_id=USER,
        type=MemoryType.episode,
        content="User booked a flight to Rome.",
        entities=[" Rome ", "", "TRAVEL"],
        ttl_days=7,
        source_turn_id="turn_1",
    )
    assert item.entities == ["rome", "travel"]
    assert item.source_turn_id == "turn_1"
    assert item.expires_at == clock.value + __import__("datetime").timedelta(days=7)


def test_remember_default_ttl_per_type(clock, service):
    session = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.session, content="Comparing plans.")
    profile = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Likes tea.")
    episode = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.episode, content="Escalated ticket 5.")
    procedure = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.procedure, content="Check logs first.")

    assert (session.expires_at - clock.value).days == 1
    assert (profile.expires_at - clock.value).days == 180
    assert (episode.expires_at - clock.value).days == 30
    assert procedure.expires_at is None


def test_item_cap_allows_writes_under_the_limit(clock):
    service = make_service(clock, max_items_per_user=2)
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Likes tea.")
    second = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Likes coffee.")
    assert second.status == MemoryStatus.active


def test_item_cap_counts_only_active_unexpired_items(clock):
    service = make_service(clock, max_items_per_user=1)
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.episode, content="Old event.", ttl_days=1)
    clock.advance(days=2)
    # The old item is expired, so the cap is free again.
    item = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Likes tea.")
    assert item.status == MemoryStatus.active


def test_secret_guard_matches_all_patterns():
    assert looks_sensitive("my password: hunter2")
    assert looks_sensitive("client_secret=abc")
    assert looks_sensitive("sk-abcdefghijklmnop1234")
    assert looks_sensitive("Authorization: Bearer abcdefghijklmnop1234")
    assert looks_sensitive("AKIAABCDEFGHIJKLMNOP")
    assert not looks_sensitive("I prefer EUR currency and short answers.")


def test_secret_refusal_writes_audit_and_counter(clock):
    service = make_service(clock)
    with pytest.raises(SensitiveContentError):
        service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="password=hunter2")

    assert service.audit.recent(tenant_id=TENANT, user_id=USER)[0]["event"] == "memory.remember.rejected"
    assert service.telemetry.snapshot(TENANT, USER)["secret_refusals"] == 1
    assert service.list_items(tenant_id=TENANT, user_id=USER, include_inactive=True) == []


# --- recall -----------------------------------------------------------------


def test_recall_filters_by_type_and_limit(service):
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, key="currency", content="Prefers EUR currency.")
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.procedure, key="review", content="Review currency changes in pairs.")
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.episode, key="trip", content="Trip to Rome was refunded.")

    procedures = service.recall(tenant_id=TENANT, user_id=USER, query="currency", types=["procedure"])
    assert [hit.item.type for hit in procedures] == [MemoryType.procedure]

    everything = service.recall(tenant_id=TENANT, user_id=USER, query="currency", limit=1)
    assert len(everything) == 1
    assert everything[0].item.key == "currency"


def test_recall_empty_query_returns_active_items_and_skips_expired(service, clock):
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.episode, content="Old event.", ttl_days=1)
    kept = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Prefers short answers.")
    clock.advance(days=2)

    hits = service.recall(tenant_id=TENANT, user_id=USER, query="")
    assert [hit.item.id for hit in hits] == [kept.id]


def test_recall_skips_item_expiring_exactly_now(service, clock):
    item = service.remember(
        tenant_id=TENANT, user_id=USER, type=MemoryType.episode, content="Borderline event.", ttl_days=1
    )
    clock.advance(days=1)
    assert clock.value == item.expires_at
    assert service.recall(tenant_id=TENANT, user_id=USER, query="borderline event") == []


def test_recall_boosts_entity_matches(service):
    service.remember(
        tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Likes quiet hotels.", entities=["travel"]
    )
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Likes quiet music.")
    hits = service.recall(tenant_id=TENANT, user_id=USER, query="travel plans")
    assert hits[0].item.entities == ["travel"]


def test_recall_falls_back_to_local_embedding_when_embedder_raises_generic_error(clock):
    class BrokenEmbedder:
        deployment = "broken"
        dimensions = 8

        def embed(self, text: str) -> list[float]:
            raise RuntimeError("model offline")

    service = make_service(clock, embedder=BrokenEmbedder())
    item = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, key="currency", content="Prefers EUR currency.")
    # Remember failed the embedding but kept the item.
    assert item.content_vector is None
    hits = service.recall(tenant_id=TENANT, user_id=USER, query="which currency")
    assert hits and hits[0].item.key == "currency"


# --- forget -----------------------------------------------------------------


def test_forget_by_ids_ignores_unknown_and_inactive(service, clock):
    first = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Likes tea.")
    second = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Likes coffee.")

    assert service.forget(tenant_id=TENANT, user_id=USER, ids=[first.id, "mem_missing"]) == 1
    # Deleting the same id again does not count it twice.
    assert service.forget(tenant_id=TENANT, user_id=USER, ids=[first.id]) == 0
    assert [item.id for item in service.list_items(tenant_id=TENANT, user_id=USER)] == [second.id]
    event = service.audit.recent(tenant_id=TENANT, user_id=USER)[0]
    assert event["event"] == "memory.forget" and event["deleted"] == 0


def test_forget_on_empty_user_records_audit_with_zero(service):
    assert service.forget(tenant_id=TENANT, user_id=USER, key="currency") == 0
    assert service.audit.recent(tenant_id=TENANT, user_id=USER)[0]["deleted"] == 0


# --- review -----------------------------------------------------------------


def test_review_rejects_bad_decision_and_wrong_user(service):
    item = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.procedure, content="Deploy carefully.")
    with pytest.raises(InvalidMemoryRequest, match="approve or reject"):
        service.review(tenant_id=TENANT, user_id=USER, item_id=item.id, decision="maybe")
    with pytest.raises(InvalidMemoryRequest, match="not found"):
        service.review(tenant_id=TENANT, user_id="u_other", item_id=item.id, decision="approve")


def test_review_does_not_resurrect_deleted_items(service):
    item = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.procedure, content="Deploy carefully.")
    service.forget(tenant_id=TENANT, user_id=USER, ids=[item.id])

    approved = service.review(tenant_id=TENANT, user_id=USER, item_id=item.id, decision="approve")
    assert approved.review_status == "approved"
    assert approved.status == MemoryStatus.deleted


# --- maintenance ------------------------------------------------------------


def test_purge_with_negative_retention_is_treated_as_zero_and_respects_tenant(service, clock):
    store = service._store
    contoso = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Contoso note.")
    fabrikam = service.remember(tenant_id="fabrikam", user_id=USER, type=MemoryType.profile, content="Fabrikam note.")
    service.forget(tenant_id=TENANT, user_id=USER, ids=[contoso.id])
    service.forget(tenant_id="fabrikam", user_id=USER, ids=[fabrikam.id])
    clock.advance(days=1)

    assert service.purge(tenant_id=TENANT, retention_days=-5) == 1
    remaining = {item.id for item in store.list_all()}
    assert contoso.id not in remaining
    assert fabrikam.id in remaining


def test_purge_drops_superseded_and_expired_items(service, clock):
    store = service._store
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, key="currency", content="Prefers EUR.")
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, key="currency", content="Prefers USD.")
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.episode, content="Short event.", ttl_days=1)
    clock.advance(days=2)
    assert service.sweep_expired(tenant_id=TENANT) == 1

    clock.advance(days=31)
    assert service.purge(tenant_id=TENANT, retention_days=30) == 2
    assert [item.key for item in store.list_all(TENANT)] == ["currency"]


def test_sweep_expired_scoped_to_tenant(service, clock):
    store = service._store
    expired = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.session, content="Session note.")
    other = service.remember(tenant_id="fabrikam", user_id=USER, type=MemoryType.session, content="Other note.")
    kept = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Profile note.")
    clock.advance(days=2)

    assert service.sweep_expired(tenant_id=TENANT) == 1
    assert store.get(TENANT, expired.id).status == MemoryStatus.expired
    assert store.get(TENANT, kept.id).status == MemoryStatus.active
    assert store.get("fabrikam", other.id).status == MemoryStatus.active


def test_consolidate_keeps_keyless_items_and_merges_duplicates(clock, service):
    store = service._store
    now = clock.value

    def raw(item_id: str, key: str | None, content: str, minutes: int) -> None:
        from app.models import MemoryItem

        store.put(
            MemoryItem(
                id=item_id,
                tenant_id=TENANT,
                user_id=USER,
                type=MemoryType.profile,
                key=key,
                content=content,
                created_at=now,
                updated_at=now + __import__("datetime").timedelta(minutes=minutes),
            )
        )

    raw("mem_old", "currency", "Prefers EUR.", 0)
    raw("mem_new", "currency", "Prefers USD.", 10)
    raw("mem_a", None, "Keyless note A.", 1)
    raw("mem_b", None, "Keyless note B.", 2)

    stats = service.consolidate(tenant_id=TENANT, user_id=USER)

    assert stats == {"expired": 0, "merged": 1, "remaining": 3}
    assert store.get(TENANT, "mem_old").status == MemoryStatus.superseded
    assert store.get(TENANT, "mem_old").superseded_by == "mem_new"
    assert store.get(TENANT, "mem_new").status == MemoryStatus.active
    assert store.get(TENANT, "mem_a").status == MemoryStatus.active


def test_list_items_include_inactive_returns_newest_first(service, clock):
    first = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="First note.")
    clock.advance(minutes=5)
    second = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Second note.")
    service.forget(tenant_id=TENANT, user_id=USER, ids=[second.id])

    active = service.list_items(tenant_id=TENANT, user_id=USER)
    everything = service.list_items(tenant_id=TENANT, user_id=USER, include_inactive=True)
    assert [item.id for item in active] == [first.id]
    assert {item.id for item in everything} == {first.id, second.id}


# --- extractor --------------------------------------------------------------


def test_extractor_extra_cases():
    assert extract("") == []
    assert extract("hello there") == []
    assert extract("My timezone is CET.")[0].key == "timezone"
    assert extract("I live in Berlin.")[0].key == "city"
    assert extract("My favourite editor is vim.")[0].key is None
    assert extract("Please remember: I use vim every day.")[0].content == "I use vim every day."
    assert extract("Procedure: restart the API with the smoke test.")[0].type == MemoryType.procedure
    assert extract("From now on I prefer USD.")[0].kind == "remember"
    assert extract("Delete my currency preference")[0].kind == "forget"
    assert extract("Remove all my memories")[0].content == "*"


def test_slot_helpers_handle_empty_and_punctuation():
    assert slug_key("!!!") is None
    assert slug_key("Check  API   breaks") == "check_api_breaks"
    assert guess_slot("nothing about slots here") is None
    assert guess_slot("I like short answers in English") == "answer_style"
    assert guess_slot("I like English") == "language"


# --- harness turn edges -----------------------------------------------------


def test_turn_keyless_preference_then_forget_by_text_match(service):
    saved = run_turn(service, tenant_id=TENANT, user_id=USER, message="I prefer Vim.")
    assert saved["remembered"] and saved["remembered"][0].key is None
    assert "superseded" not in saved["answer"]

    forgotten = run_turn(service, tenant_id=TENANT, user_id=USER, message="Forget Vim.")
    assert forgotten["forgotten"] == 1
    assert forgotten["answer"] == "Done. I forgot 1 memory item(s)."


def test_turn_forget_without_matching_memory_reports_nothing(service):
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Prefers tea.")
    result = run_turn(service, tenant_id=TENANT, user_id=USER, message="Forget the iguana.")
    assert result["forgotten"] == 0
    assert result["steps"][2]["detail"] == "forgot 0 item(s)"
    # The profile item is still recalled by default, so the turn still answers from memory.
    assert result["answer"].startswith("From memory:")


def test_turn_forget_everything_deletes_all(service):
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Prefers tea.")
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Likes trains.")
    result = run_turn(service, tenant_id=TENANT, user_id=USER, message="forget everything")
    assert result["forgotten"] == 2
    assert service.list_items(tenant_id=TENANT, user_id=USER) == []


def test_turn_remembers_supersedes_and_forgets_in_one_go(service):
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, key="currency", content="Prefers EUR currency.")
    result = run_turn(service, tenant_id=TENANT, user_id=USER, message="I prefer USD currency.")
    assert "The older value for the same slot is now superseded." in result["answer"]


def test_turn_item_limit_marks_step_warn_and_explains(clock):
    service = make_service(clock, max_items_per_user=1)
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, key="currency", content="Prefers EUR currency.")

    result = run_turn(service, tenant_id=TENANT, user_id=USER, message="Remember that my city is Berlin.")

    remember_step = next(step for step in result["steps"] if step["key"] == "remember")
    assert remember_step["status"] == "warn"
    assert result["limited"]
    assert result["remembered"] == []
    assert result["answer"] == "I could not save that: the memory item limit for this user is reached."


def test_turn_with_empty_knowledge_result_marks_step_skip(service):
    class EmptyKnowledge:
        def search(self, query: str, top: int = 3):
            return []

    result = run_turn(
        service, tenant_id=TENANT, user_id=USER, message="What is the travel policy?", knowledge=EmptyKnowledge()
    )
    step = next(step for step in result["steps"] if step["key"] == "knowledge")
    assert step["status"] == "skip"
    assert step["detail"] == "No knowledge passage matched"


def test_turn_with_generic_knowledge_error_stays_alive(service):
    class BrokenKnowledge:
        def search(self, query: str, top: int = 3):
            raise RuntimeError("search down")

    result = run_turn(
        service, tenant_id=TENANT, user_id=USER, message="What is the travel policy?", knowledge=BrokenKnowledge()
    )
    step = next(step for step in result["steps"] if step["key"] == "knowledge")
    assert step["status"] == "warn"
    assert "RuntimeError" in step["detail"]


def test_turn_model_is_not_called_without_memory_or_knowledge(service):
    class CountingModel:
        deployment = "gpt-4o-mini"

        def __init__(self) -> None:
            self.calls = 0

        def complete(self, messages):
            self.calls += 1
            return "should not happen"

    model = CountingModel()
    result = run_turn(service, tenant_id=TENANT, user_id=USER, message="hello there", model=model)
    assert model.calls == 0
    assert result["answer_source"] == "deterministic"
    assert result["answer"] == "I have no stored memory that matches this yet."


def test_turn_session_id_defaults_and_is_echoed(service):
    first = run_turn(service, tenant_id=TENANT, user_id=USER, message="hello")
    assert first["session_id"].startswith("sess_") and len(first["session_id"]) == 17
    second = run_turn(service, tenant_id=TENANT, user_id=USER, message="hello", session_id="s-fixed")
    assert second["session_id"] == "s-fixed"


def test_turn_rejects_blank_message(service):
    with pytest.raises(InvalidMemoryRequest, match="message must not be empty"):
        run_turn(service, tenant_id=TENANT, user_id=USER, message="   ")


def test_turn_forget_with_only_punctuation_deletes_nothing(service):
    service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, content="Prefers tea.")
    result = run_turn(service, tenant_id=TENANT, user_id=USER, message="Forget !!!")
    assert result["forgotten"] == 0
    assert result["steps"][2]["detail"] == "forgot 0 item(s)"


def test_recall_falls_back_to_local_embedding_when_embedder_raises_embedding_error(clock):
    from app.embeddings import EmbeddingError

    class OfflineEmbedder:
        deployment = "offline"
        dimensions = 8

        def embed(self, text: str) -> list[float]:
            raise EmbeddingError("model offline")

    service = make_service(clock, embedder=OfflineEmbedder())
    item = service.remember(tenant_id=TENANT, user_id=USER, type=MemoryType.profile, key="currency", content="Prefers EUR currency.")
    assert item.content_vector is None
    hits = service.recall(tenant_id=TENANT, user_id=USER, query="which currency")
    assert hits and hits[0].item.key == "currency"
