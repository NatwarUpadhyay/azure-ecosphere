"""Phase 3 tests: embeddings, knowledge retrieval, review, hard purge."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.config import Settings
from app.embeddings import (
    EmbeddingError,
    FoundryEmbeddingClient,
    cosine_similarity,
    deterministic_embedding,
)
from app.harness import run_turn
from app.knowledge import KnowledgeError, SearchKnowledgeClient
from app.main import VERSION, create_app
from app.models import MemoryType
from app.service import MemoryService
from app.store import InMemoryStore
from conftest import FakeClock

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}


class FakeEmbedder:
    deployment = "fake-embed"
    dimensions = 4

    def __init__(self, *, error: Exception | None = None) -> None:
        self.calls: list[str] = []
        self.error = error

    def embed(self, text: str) -> list[float]:
        self.calls.append(text)
        if self.error is not None:
            raise self.error
        return [1.0, 0.0, 0.0, 0.0] if "currency" in text.lower() else [0.0, 1.0, 0.0, 0.0]


class FakeKnowledge:
    def __init__(self, *, error: Exception | None = None) -> None:
        self.error = error
        self.queries: list[tuple[str, int]] = []

    def search(self, query: str, top: int = 3):
        self.queries.append((query, top))
        if self.error is not None:
            raise self.error
        return [
            {
                "id": "policy-expense",
                "title": "Expense policy",
                "content": "Meals over 50 EUR need a receipt.",
                "score": 0.91,
                "url": None,
            }
        ]


class FakeModel:
    deployment = "gpt-4o-mini"

    def __init__(self) -> None:
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        return "Meals over 50 EUR need a receipt [Expense policy]."


# --- embeddings -------------------------------------------------------------


def test_deterministic_embedding_is_stable_and_normalized():
    first = deterministic_embedding("User prefers EUR currency", dimensions=64)
    second = deterministic_embedding("User prefers EUR currency", dimensions=64)
    assert first == second
    assert len(first) == 64
    norm = sum(value * value for value in first) ** 0.5
    assert abs(norm - 1.0) < 1e-6


def test_deterministic_embedding_ranks_related_text_higher():
    query = deterministic_embedding("which currency should I use")
    related = deterministic_embedding("User prefers EUR currency and short answers")
    unrelated = deterministic_embedding("User lives in Berlin and likes hiking")
    assert cosine_similarity(query, related) > cosine_similarity(query, unrelated)


def test_foundry_embedding_client_posts_and_reads_vector():
    calls: list[tuple[str, dict, dict]] = []

    def fake_post(url: str, headers: dict, payload: dict) -> dict:
        calls.append((url, headers, payload))
        return {"data": [{"embedding": [0.1, 0.2, 0.3]}]}

    client = FoundryEmbeddingClient(
        "https://example.services.ai.azure.com/",
        "text-embedding-3-small",
        api_key="test-key",
        http_post=fake_post,
    )
    vector = client.embed("User prefers EUR currency.")

    assert vector == [0.1, 0.2, 0.3]
    url, headers, payload = calls[0]
    assert url == (
        "https://example.services.ai.azure.com/openai/deployments/"
        "text-embedding-3-small/embeddings?api-version=2024-10-21"
    )
    assert headers["api-key"] == "test-key"
    assert payload == {"input": "User prefers EUR currency."}


def test_foundry_embedding_client_uses_entra_token_and_errors_on_bad_body():
    class FakeCredential:
        def get_token(self, scope: str):
            assert scope == "https://ai.azure.com/.default"

            class Token:
                token = "entra-token"

            return Token()

    seen: dict = {}

    def fake_post(url: str, headers: dict, payload: dict) -> dict:
        seen.update(headers)
        return {"data": []}

    client = FoundryEmbeddingClient(
        "https://example.services.ai.azure.com",
        "text-embedding-3-small",
        credential=FakeCredential(),
        http_post=fake_post,
    )
    try:
        client.embed("hello")
    except EmbeddingError as exc:
        assert "no vector" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected EmbeddingError")
    assert seen["Authorization"] == "Bearer entra-token"


def test_remember_stores_content_vector_when_embedder_is_configured(clock):
    store = InMemoryStore()
    embedder = FakeEmbedder()
    service = MemoryService(store, clock=clock, embedder=embedder)

    item = service.remember(
        tenant_id="contoso",
        user_id="u_482",
        type=MemoryType.profile,
        key="currency",
        content="User prefers EUR currency.",
    )

    assert item.content_vector == [1.0, 0.0, 0.0, 0.0]
    assert embedder.calls == ["User prefers EUR currency."]
    stored = store.get("contoso", item.id)
    assert stored is not None and stored.content_vector == [1.0, 0.0, 0.0, 0.0]


def test_remember_keeps_item_when_embedding_fails(clock):
    service = MemoryService(
        InMemoryStore(),
        clock=clock,
        embedder=FakeEmbedder(error=EmbeddingError("HTTP 503")),
    )

    item = service.remember(
        tenant_id="contoso",
        user_id="u_482",
        type=MemoryType.profile,
        key="currency",
        content="User prefers EUR currency.",
    )

    assert item.content_vector is None
    assert any(event["event"] == "memory.embedding.failed" for event in service.audit.events)


def test_recall_uses_semantic_score_with_local_embedding(service):
    service.remember(
        tenant_id="contoso",
        user_id="u_482",
        type=MemoryType.profile,
        key="currency",
        content="User prefers EUR currency and short answers.",
    )
    service.remember(
        tenant_id="contoso",
        user_id="u_482",
        type=MemoryType.profile,
        key="city",
        content="User lives in Berlin and likes hiking.",
    )

    hits = service.recall(
        tenant_id="contoso",
        user_id="u_482",
        query="which currency should I use?",
    )

    assert hits[0].item.key == "currency"


# --- knowledge retrieval ----------------------------------------------------


def test_search_client_parses_rows_into_citations():
    calls: list[tuple[str, dict, dict]] = []

    def fake_post(url: str, headers: dict, payload: dict) -> dict:
        calls.append((url, headers, payload))
        return {
            "value": [
                {
                    "@search.score": 1.25,
                    "id": "doc-1",
                    "title": "Expense policy",
                    "content": "Meals over 50 EUR need a receipt.",
                    "url": "https://contoso.example/expenses",
                },
                {"id": "doc-2", "name": "Travel", "text": "Book with the portal."},
                {"id": "doc-3"},
                "not-a-dict",
            ]
        }

    client = SearchKnowledgeClient(
        "https://example.search.windows.net/",
        "ecosphere-policies",
        api_key="search-key",
        http_post=fake_post,
    )
    hits = client.search("expense limit", top=3)

    assert [hit["id"] for hit in hits] == ["doc-1", "doc-2"]
    assert hits[0]["title"] == "Expense policy"
    assert hits[0]["score"] == 1.25
    assert hits[1]["title"] == "Travel"
    assert hits[1]["content"] == "Book with the portal."
    url, headers, payload = calls[0]
    assert url == (
        "https://example.search.windows.net/indexes('ecosphere-policies')"
        "/docs/search?api-version=2024-07-01"
    )
    assert headers["api-key"] == "search-key"
    assert payload == {"search": "expense limit", "top": 3}


def test_search_client_reports_http_errors():
    def fake_post(url: str, headers: dict, payload: dict) -> dict:
        raise KnowledgeError("Knowledge search returned HTTP 403")

    client = SearchKnowledgeClient(
        "https://example.search.windows.net",
        "ecosphere-policies",
        api_key="search-key",
        http_post=fake_post,
    )
    try:
        client.search("anything")
    except KnowledgeError as exc:
        assert "403" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected KnowledgeError")


def test_knowledge_query_endpoint_returns_503_when_off():
    client = TestClient(create_app(service=MemoryService(InMemoryStore())))
    response = client.post(
        "/v1/knowledge/query", headers=HEADERS, json={"query": "expense limit"}
    )
    assert response.status_code == 503
    assert "ECOSPHERE_KNOWLEDGE_ENDPOINT" in response.json()["detail"]


def test_knowledge_query_endpoint_returns_hits_and_counts():
    app = create_app(service=MemoryService(InMemoryStore()))
    app.state.knowledge = FakeKnowledge()
    client = TestClient(app)

    response = client.post("/v1/knowledge/query", headers=HEADERS, json={"query": "expense", "top": 2})

    assert response.status_code == 200
    body = response.json()
    assert body["hits"][0]["title"] == "Expense policy"
    assert body["hits"][0]["score"] == 0.91
    usage = client.get("/v1/usage", headers=HEADERS).json()
    assert usage["counters"]["knowledge_queries"] == 1


def test_knowledge_query_endpoint_returns_502_on_backend_error():
    app = create_app(service=MemoryService(InMemoryStore()))
    app.state.knowledge = FakeKnowledge(error=KnowledgeError("Knowledge search returned HTTP 500"))
    client = TestClient(app)

    response = client.post("/v1/knowledge/query", headers=HEADERS, json={"query": "expense"})
    assert response.status_code == 502


def test_turn_adds_knowledge_step_and_citations(service):
    result = run_turn(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message="What is the meal expense limit?",
        knowledge=FakeKnowledge(),
    )

    keys = [step["key"] for step in result["steps"]]
    assert keys == ["receive", "extract", "remember", "recall", "knowledge", "answer"]
    assert result["citations"][0].title == "Expense policy"
    assert "[Expense policy]" in result["answer"]


def test_turn_passes_knowledge_to_model_and_keeps_model_answer(service):
    model = FakeModel()
    result = run_turn(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message="What is the meal expense limit?",
        model=model,
        knowledge=FakeKnowledge(),
    )

    assert result["answer_source"] == "model"
    assert "Knowledge passages:" in model.calls[0][1]["content"]
    assert "[Expense policy]" in model.calls[0][1]["content"]


def test_turn_survives_knowledge_failure(service):
    service.remember(
        tenant_id="contoso",
        user_id="u_482",
        type=MemoryType.profile,
        key="currency",
        content="User prefers EUR currency.",
    )
    result = run_turn(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message="Which currency should I use?",
        knowledge=FakeKnowledge(error=KnowledgeError("HTTP 500")),
    )

    knowledge_step = next(step for step in result["steps"] if step["key"] == "knowledge")
    assert knowledge_step["status"] == "warn"
    assert result["citations"] == []
    assert "EUR" in result["answer"]


# --- review -----------------------------------------------------------------


def test_review_approve_marks_item_approved(service):
    item = service.remember(
        tenant_id="contoso",
        user_id="u_482",
        type=MemoryType.procedure,
        key="pr_review",
        content="Check tests, then dependencies, then breaking changes.",
    )

    reviewed = service.review(
        tenant_id="contoso",
        user_id="u_482",
        item_id=item.id,
        decision="approve",
    )

    assert reviewed.review_status == "approved"
    assert reviewed.status.value == "active"
    assert any(event["event"] == "memory.review" for event in service.audit.events)


def test_review_reject_hides_item_from_recall(service):
    item = service.remember(
        tenant_id="contoso",
        user_id="u_482",
        type=MemoryType.procedure,
        key="deploy",
        content="Deploy on Friday afternoon without a change ticket.",
    )

    reviewed = service.review(
        tenant_id="contoso",
        user_id="u_482",
        item_id=item.id,
        decision="reject",
    )

    assert reviewed.review_status == "rejected"
    assert reviewed.status.value == "deleted"
    hits = service.recall(tenant_id="contoso", user_id="u_482", query="deploy on friday")
    assert all(hit.item.id != item.id for hit in hits)


def test_review_unknown_item_returns_404():
    client = TestClient(create_app(service=MemoryService(InMemoryStore())))
    response = client.post(
        "/v1/memory/review",
        headers=HEADERS,
        json={"id": "mem_missing", "decision": "approve"},
    )
    assert response.status_code == 404


# --- hard purge -------------------------------------------------------------


def test_purge_hard_deletes_inactive_items_past_retention(clock):
    store = InMemoryStore()
    service = MemoryService(store, clock=clock)
    deleted_item = service.remember(
        tenant_id="contoso", user_id="u_482", type=MemoryType.profile, key="currency",
        content="User prefers EUR currency.",
    )
    active_item = service.remember(
        tenant_id="contoso", user_id="u_482", type=MemoryType.profile, key="city",
        content="User lives in Berlin.",
    )
    service.forget(tenant_id="contoso", user_id="u_482", key="currency")
    clock.advance(days=31)

    purged = service.purge(tenant_id="contoso", retention_days=30)

    assert purged == 1
    ids = {item.id for item in store.list_all("contoso")}
    assert deleted_item.id not in ids
    assert active_item.id in ids
    assert any(
        event["event"] == "memory.purge" and event["purged"] == 1
        for event in service.audit.events
    )


def test_purge_keeps_recent_inactive_items(clock):
    service = MemoryService(InMemoryStore(), clock=clock)
    service.remember(
        tenant_id="contoso", user_id="u_482", type=MemoryType.profile, key="currency",
        content="User prefers EUR currency.",
    )
    service.forget(tenant_id="contoso", user_id="u_482", key="currency")
    clock.advance(days=5)

    assert service.purge(retention_days=30) == 0


def test_admin_purge_requires_token():
    settings = Settings()
    app = create_app(service=MemoryService(InMemoryStore()), settings=settings)
    client = TestClient(app)

    disabled = client.post("/v1/admin/purge", headers={"X-Ecosphere-Admin-Token": "x"})
    assert disabled.status_code == 503

    settings = Settings(admin_token="admin-secret")
    app = create_app(service=MemoryService(InMemoryStore()), settings=settings)
    client = TestClient(app)

    missing = client.post("/v1/admin/purge")
    assert missing.status_code == 401
    wrong = client.post("/v1/admin/purge", headers={"X-Ecosphere-Admin-Token": "nope"})
    assert wrong.status_code == 401
    ok = client.post(
        "/v1/admin/purge?retention_days=0",
        headers={"X-Ecosphere-Admin-Token": "admin-secret"},
    )
    assert ok.status_code == 200
    assert ok.json() == {"purged": 0, "retention_days": 0}


def test_admin_purge_removes_forgotten_items_end_to_end():
    settings = Settings(admin_token="admin-secret")
    app = create_app(service=MemoryService(InMemoryStore()), settings=settings)
    client = TestClient(app)
    item = client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "profile", "key": "currency", "content": "User prefers EUR currency."},
    ).json()
    client.post("/v1/memory/forget", headers=HEADERS, json={"key": "currency"})

    response = client.post(
        "/v1/admin/purge?retention_days=0",
        headers={"X-Ecosphere-Admin-Token": "admin-secret"},
    )

    assert response.json()["purged"] == 1
    items = client.get("/v1/memory/items?include_inactive=true", headers=HEADERS).json()
    assert all(stored["id"] != item["id"] for stored in items)


# --- health and version -----------------------------------------------------


def test_healthz_reports_embedding_and_knowledge_modes():
    health = TestClient(create_app(service=MemoryService(InMemoryStore()))).get("/healthz").json()
    assert health["version"] == VERSION
    assert health["embedding_mode"] == "local"
    assert health["knowledge"] == "off"


# --- vector search candidates -----------------------------------------------


class RecordingStore(InMemoryStore):
    def __init__(self) -> None:
        super().__init__()
        self.vector_calls: list[tuple[str, str, int]] = []

    def search_vector(self, tenant_id, user_id, vector, limit=25):
        self.vector_calls.append((tenant_id, user_id, limit))
        return super().search_vector(tenant_id, user_id, vector, limit)


def test_recall_uses_store_vector_search_when_embedder_is_set(clock):
    store = RecordingStore()
    service = MemoryService(store, clock=clock, embedder=FakeEmbedder())
    service.remember(
        tenant_id="contoso", user_id="u_482", type=MemoryType.profile, key="currency",
        content="User prefers EUR currency.",
    )
    service.remember(
        tenant_id="contoso", user_id="u_482", type=MemoryType.profile, key="city",
        content="User lives in Berlin.",
    )

    hits = service.recall(tenant_id="contoso", user_id="u_482", query="which currency should I use?")

    assert store.vector_calls == [("contoso", "u_482", 25)]
    assert hits[0].item.key == "currency"


def test_recall_skips_vector_search_without_embedder(service):
    service.remember(
        tenant_id="contoso", user_id="u_482", type=MemoryType.profile, key="currency",
        content="User prefers EUR currency.",
    )
    hits = service.recall(tenant_id="contoso", user_id="u_482", query="currency")
    assert hits and hits[0].item.key == "currency"


class SubsetStore(InMemoryStore):
    """Returns only the top vector hit, to test that extras are added back."""

    def search_vector(self, tenant_id, user_id, vector, limit=25):
        items = super().search_vector(tenant_id, user_id, vector, limit)
        return items[:1]


def test_recall_adds_profile_and_vectorless_items_back(clock):
    store = SubsetStore()

    class OnlyCurrencyEmbedder(FakeEmbedder):
        def embed(self, text: str) -> list[float]:
            if "currency" in text.lower():
                return [1.0, 0.0, 0.0, 0.0]
            return [0.0, 1.0, 0.0, 0.0]

    service = MemoryService(store, clock=clock, embedder=OnlyCurrencyEmbedder())
    service.remember(
        tenant_id="contoso", user_id="u_482", type=MemoryType.profile, key="currency",
        content="User prefers EUR currency.",
    )
    service.remember(
        tenant_id="contoso", user_id="u_482", type=MemoryType.profile, key="city",
        content="User lives in Berlin.",
    )
    episode = service.remember(
        tenant_id="contoso", user_id="u_482", type=MemoryType.episode, key="trip",
        content="User booked a trip to Rome.",
    )
    # Simulate a legacy item that was stored before embeddings existed.
    stored = store.get("contoso", episode.id)
    assert stored is not None
    stored.content_vector = None
    store.put(stored)

    hits = service.recall(
        tenant_id="contoso", user_id="u_482", query="trip and currency and city", limit=10
    )
    keys = {hit.item.key for hit in hits}
    assert {"currency", "city", "trip"} <= keys


class FailingVectorStore(InMemoryStore):
    def search_vector(self, tenant_id, user_id, vector, limit=25):
        raise RuntimeError("cosmos unavailable")


def test_recall_falls_back_when_vector_search_fails(clock):
    service = MemoryService(FailingVectorStore(), clock=clock, embedder=FakeEmbedder())
    service.remember(
        tenant_id="contoso", user_id="u_482", type=MemoryType.profile, key="currency",
        content="User prefers EUR currency.",
    )

    hits = service.recall(tenant_id="contoso", user_id="u_482", query="currency")

    assert hits and hits[0].item.key == "currency"
    assert any(event["event"] == "memory.recall.vector_failed" for event in service.audit.events)


def test_cosmos_search_vector_builds_vector_distance_query():
    from app.store_cosmos import CosmosMemoryStore

    calls: list[dict] = []

    class FakeContainer:
        def query_items(self, **kwargs):
            calls.append(kwargs)
            return []

    store = object.__new__(CosmosMemoryStore)
    store._container = FakeContainer()  # type: ignore[attr-defined]

    rows = store.search_vector("contoso", "u_482", [0.5, 0.5], limit=7)

    assert rows == []
    query = calls[0]["query"]
    assert "SELECT TOP 7 *" in query
    assert "VectorDistance(c.content_vector, @vector)" in query
    assert calls[0]["partition_key"] == "contoso"
    params = {item["name"]: item["value"] for item in calls[0]["parameters"]}
    assert params["@vector"] == [0.5, 0.5]
    assert params["@tenant"] == "contoso"
    assert params["@user"] == "u_482"
