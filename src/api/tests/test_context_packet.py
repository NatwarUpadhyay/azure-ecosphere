"""Tests for the context packet preview (context engineering made visible)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.context_packet import (
    ASSEMBLY_ORDER,
    CONTEXT_VERSION,
    DEFAULT_BUDGET_TOKENS,
    INSTRUCTIONS,
    NOT_VERIFIED,
    build_context_packet,
    estimate_tokens,
)
from app.main import create_app
from app.models import MemoryType
from app.service import InvalidMemoryRequest, MemoryService, SensitiveContentError
from app.store import InMemoryStore

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}


def make_client() -> TestClient:
    return TestClient(create_app(service=MemoryService(InMemoryStore())))


def service_with_memory() -> MemoryService:
    service = MemoryService(InMemoryStore())
    service.remember(tenant_id="contoso", user_id="u_482", type=MemoryType.profile, key="currency",
                     content="I prefer EUR currency and short answers.")
    service.remember(tenant_id="contoso", user_id="u_482", type=MemoryType.procedure, key="review_pull_request",
                     content="To review a pull request, check test coverage first, then new dependencies.")
    return service


def hit(item_id: str, content: str, *, key: str = "k", score: float = 0.5, type: str = "profile") -> dict:
    return {"id": item_id, "type": type, "key": key, "content": content, "score": score}


# --- pure builder ---------------------------------------------------------------


def test_estimate_tokens_rounds_up_by_four_chars():
    assert estimate_tokens("") == 0
    assert estimate_tokens("a") == 1
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("abcde") == 2


def test_packet_assembly_order_and_always_included_blocks():
    packet = build_context_packet(message="Which currency should I use?", hits=[])
    assert packet["context_version"] == CONTEXT_VERSION
    assert packet["assembly_order"] == ASSEMBLY_ORDER
    assert [s["kind"] for s in packet["sections"]] == ASSEMBLY_ORDER
    instructions, memory, knowledge, user_message = packet["sections"]
    assert instructions["items"][0]["content"] == INSTRUCTIONS
    assert memory["included"] == 0 and memory["total"] == 0
    assert knowledge["items"] == [] and knowledge["configured"] is False
    assert user_message["items"][0]["content"] == "Which currency should I use?"
    rendered = packet["rendered"]
    assert rendered.index("[instructions]") < rendered.index("[user_message]")
    assert "[memory]" not in rendered and "[knowledge]" not in rendered
    assert packet["not_verified"] == NOT_VERIFIED
    assert "chars/4" in packet["token_budget"]["estimator"]


def test_packet_includes_memory_in_score_order():
    packet = build_context_packet(
        message="Which currency should I use?",
        hits=[hit("m1", "I prefer EUR currency.", key="currency", score=0.67),
              hit("m2", "Short answers please.", score=0.41)],
    )
    memory = packet["sections"][1]
    assert memory["included"] == 2 and memory["total"] == 2
    assert [item["id"] for item in memory["items"]] == ["m1", "m2"]
    rendered = packet["rendered"]
    assert rendered.index("I prefer EUR currency.") < rendered.index("Short answers please.")
    assert "profile/currency, score 0.67" in rendered
    assert packet["counts"]["memory_included"] == 2
    assert packet["counts"]["memory_dropped"] == 0


def test_packet_drops_memory_that_does_not_fit_the_budget():
    hits = [hit(f"m{i}", f"memory item number {i} " + "x" * 80, score=1.0 - i / 10) for i in range(5)]
    packet = build_context_packet(message="hi", hits=hits, budget_tokens=120)

    memory = packet["sections"][1]
    dropped = [item for item in memory["items"] if item["status"] == "dropped"]
    kept = [item for item in memory["items"] if item["status"] == "included"]
    assert kept and dropped
    assert all(item["reason"] == "outside token budget" for item in dropped)
    assert packet["counts"]["memory_dropped"] == len(dropped)
    assert f"[memory omitted: {len(dropped)} item(s) over budget]" in packet["rendered"]
    memory_rendered = packet["rendered"].split("[memory]")[1].split("[memory omitted")[0]
    for item in dropped:
        assert item["content"] not in memory_rendered
    for item in kept:
        assert item["content"] in memory_rendered
    assert packet["token_budget"]["used_tokens"] <= packet["token_budget"]["limit_tokens"]
    assert packet["token_budget"]["over_budget"] is False


def test_user_message_always_included_even_over_budget():
    long_message = "x" * 8000
    packet = build_context_packet(message=long_message, hits=[hit("m1", "z" * 4000)], budget_tokens=64)
    assert packet["counts"]["memory_included"] == 0
    assert packet["token_budget"]["over_budget"] is True
    assert packet["token_budget"]["remaining_tokens"] == 0
    assert long_message in packet["rendered"]
    assert packet["sections"][3]["tokens"] == estimate_tokens(long_message)


def test_packet_is_deterministic_and_hash_tracks_memory_ids():
    hits = [hit("m1", "I prefer EUR currency.", key="currency", score=0.67)]
    a = build_context_packet(message="Which currency?", hits=hits)
    b = build_context_packet(message="Which currency?", hits=hits)
    c = build_context_packet(message="Which currency?", hits=[])
    d = build_context_packet(message="What about my review rule?", hits=hits)
    assert a["context_hash"] == b["context_hash"]
    assert a["context_hash"] != c["context_hash"]
    assert a["context_hash"] != d["context_hash"]
    assert len(a["context_hash"]) == 64


def test_packet_hash_tracks_the_budget_and_what_was_dropped():
    hits = [hit("m1", "I prefer EUR currency and short answers.", key="currency", score=0.67)]
    full = build_context_packet(message="Which currency?", hits=hits, budget_tokens=1024)
    tight = build_context_packet(message="Which currency?", hits=hits, budget_tokens=64)
    assert full["counts"]["memory_included"] == 1
    assert tight["counts"]["memory_dropped"] == 1
    assert full["context_hash"] != tight["context_hash"]


def test_knowledge_passages_are_added_with_citations_when_configured():
    packet = build_context_packet(
        message="How do I review a pull request?",
        hits=[],
        citations=[{"id": "p1", "title": "Review guide", "content": "Check tests first."}],
        knowledge_configured=True,
    )
    knowledge = packet["sections"][2]
    assert knowledge["configured"] is True and knowledge["included"] == 1
    assert "[Review guide] Check tests first." in packet["rendered"]
    assert packet["counts"]["knowledge_included"] == 1


def test_knowledge_failure_is_reported_and_not_included():
    packet = build_context_packet(
        message="Hello",
        hits=[],
        citations=[{"id": "p1", "title": "Review guide", "content": "Check tests first."}],
        knowledge_configured=True,
        knowledge_error="RuntimeError",
    )
    knowledge = packet["sections"][2]
    assert knowledge["error"] == "RuntimeError"
    assert knowledge["items"] == []
    assert packet["knowledge"] == {"configured": True, "error": "RuntimeError"}
    assert "[knowledge]" not in packet["rendered"]


def test_knowledge_over_budget_is_dropped():
    packet = build_context_packet(
        message="Hello",
        hits=[],
        citations=[{"id": "p1", "title": "Big", "content": "y" * 4000}],
        knowledge_configured=True,
        budget_tokens=120,
    )
    knowledge = packet["sections"][2]
    assert knowledge["included"] == 0
    assert knowledge["items"][0]["status"] == "dropped"
    assert packet["counts"]["knowledge_dropped"] == 1
    assert "[knowledge omitted: 1 passage(s) over budget]" in packet["rendered"]


def test_default_budget_is_used_when_not_given():
    packet = build_context_packet(message="hi", hits=[])
    assert packet["token_budget"]["limit_tokens"] == DEFAULT_BUDGET_TOKENS


# --- service --------------------------------------------------------------------


def test_service_preview_is_read_only_and_audited():
    service = service_with_memory()
    before = {item.id: item.use_count for item in service.list_items(tenant_id="contoso", user_id="u_482")}
    packet = service.preview_context(tenant_id="contoso", user_id="u_482", message="Which currency should I use?")
    after = {item.id: item.use_count for item in service.list_items(tenant_id="contoso", user_id="u_482")}
    assert before == after
    assert packet["counts"]["memory_included"] >= 1
    assert "I prefer EUR currency" in packet["rendered"]
    events = service.audit.recent(tenant_id="contoso", user_id="u_482", limit=10)
    assert events[0]["event"] == "memory.context.preview"
    assert events[0]["context_hash"] == packet["context_hash"]
    assert service.telemetry.snapshot(tenant_id="contoso", user_id="u_482")["context_previews"] == 1
    assert service.audit.verify(tenant_id="contoso", user_id="u_482")["valid"] is True


def test_service_preview_never_leaks_another_users_memory():
    service = service_with_memory()
    packet = service.preview_context(tenant_id="contoso", user_id="u_999", message="Which currency should I use?")
    assert packet["counts"]["memory_included"] == 0
    assert "EUR" not in packet["rendered"]


def test_service_preview_refuses_secret_and_audits_refusal():
    service = service_with_memory()
    try:
        service.preview_context(tenant_id="contoso", user_id="u_482", message="my password=hunter2")
        raise AssertionError("expected SensitiveContentError")
    except SensitiveContentError:
        pass
    events = service.audit.recent(tenant_id="contoso", user_id="u_482", limit=1)
    assert events[0]["event"] == "memory.context.rejected"
    assert events[0]["reason"] == "secret"


def test_service_preview_with_fake_knowledge_client_and_failure():
    service = service_with_memory()

    class FakeKnowledge:
        def search(self, query, top=3):
            return [{"id": "p1", "title": "Policy", "content": "Check tests first.", "score": 0.9}]

    packet = service.preview_context(
        tenant_id="contoso", user_id="u_482", message="How do I review a pull request?", knowledge=FakeKnowledge()
    )
    assert packet["counts"]["knowledge_included"] == 1
    assert packet["knowledge"] == {"configured": True, "error": None}

    class BrokenKnowledge:
        def search(self, query, top=3):
            raise RuntimeError("search down")

    packet = service.preview_context(
        tenant_id="contoso", user_id="u_482", message="How do I review a pull request?", knowledge=BrokenKnowledge()
    )
    assert packet["knowledge"] == {"configured": True, "error": "RuntimeError"}
    assert packet["counts"]["knowledge_included"] == 0


def test_service_preview_rejects_empty_message():
    service = service_with_memory()
    try:
        service.preview_context(tenant_id="contoso", user_id="u_482", message="   ")
        raise AssertionError("expected InvalidMemoryRequest")
    except InvalidMemoryRequest:
        pass


# --- HTTP -----------------------------------------------------------------------


def test_http_context_preview_flow_and_headers_required():
    client = make_client()
    assert client.post("/v1/memory/context", json={"message": "hi"}).status_code == 422
    client.post("/v1/memory/remember", headers=HEADERS, json={
        "type": "profile", "key": "currency", "content": "I prefer EUR currency and short answers."})
    response = client.post("/v1/memory/context", headers=HEADERS, json={"message": "Which currency should I use?"})
    assert response.status_code == 200
    packet = response.json()
    assert packet["query"] == "Which currency should I use?"
    assert packet["counts"]["memory_included"] == 1
    assert "I prefer EUR currency" in packet["rendered"]
    assert packet["token_budget"]["used_tokens"] > 0
    # Same request twice gives the same hash.
    second = client.post("/v1/memory/context", headers=HEADERS, json={"message": "Which currency should I use?"}).json()
    assert second["context_hash"] == packet["context_hash"]
    # A different budget is respected.
    tight = client.post("/v1/memory/context", headers=HEADERS,
                        json={"message": "Which currency should I use?", "budget_tokens": 64}).json()
    assert tight["token_budget"]["limit_tokens"] == 64
    assert tight["counts"]["memory_included"] == 0
    assert tight["context_hash"] != packet["context_hash"]
    # Audit trail has the preview events and the chain is valid.
    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    assert any(event["event"] == "memory.context.preview" for event in audit)
    assert client.get("/v1/memory/audit/verify", headers=HEADERS).json()["valid"] is True


def test_http_context_refuses_secret_and_validates_budget():
    client = make_client()
    secret = client.post("/v1/memory/context", headers=HEADERS, json={"message": "my password=hunter2"})
    assert secret.status_code == 422
    assert "secret" in secret.json()["detail"].lower()
    too_small = client.post("/v1/memory/context", headers=HEADERS, json={"message": "hi", "budget_tokens": 8})
    assert too_small.status_code == 422
    too_big = client.post("/v1/memory/context", headers=HEADERS, json={"message": "hi", "budget_tokens": 9000})
    assert too_big.status_code == 422


def test_context_preview_does_not_use_quota():
    client = make_client()
    service = client.app.state.service
    before = client.get("/v1/usage", headers=HEADERS).json()["turns_today"]
    for _ in range(3):
        assert client.post("/v1/memory/context", headers=HEADERS, json={"message": "hello"}).status_code == 200
    after = client.get("/v1/usage", headers=HEADERS).json()["turns_today"]
    assert before == after == 0
    assert service.telemetry.snapshot(tenant_id="contoso", user_id="u_482")["context_previews"] == 3
