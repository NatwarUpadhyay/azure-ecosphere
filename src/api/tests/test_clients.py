"""Edge-case tests for the optional Azure clients: model answers, embeddings, knowledge."""

from __future__ import annotations

import httpx
import pytest

from app.answer import (
    FoundryChatClient,
    ModelError,
    build_messages,
    build_model_client,
)
from app.config import Settings
from app.embeddings import (
    EmbeddingError,
    FoundryEmbeddingClient,
    build_embedding_client,
    cosine_similarity,
    deterministic_embedding,
)
from app.knowledge import KnowledgeError, SearchKnowledgeClient, build_knowledge_client


class FakeResponse:
    def __init__(self, status_code: int = 200, payload: dict | None = None) -> None:
        self.status_code = status_code
        self._payload = payload or {}

    def json(self) -> dict:
        return self._payload


class FakeCredential:
    """Entra ID credential stub: returns a token or raises a fixed error."""

    def __init__(self, token: str = "entra-token", error: Exception | None = None) -> None:
        self.token = token
        self.error = error
        self.scopes: list[str] = []

    def get_token(self, scope: str):
        self.scopes.append(scope)
        if self.error is not None:
            raise self.error
        return type("Token", (), {"token": self.token})()


# --- model answers ----------------------------------------------------------


def test_model_client_uses_http_post_when_no_hook_is_given(monkeypatch):
    seen: dict = {}

    def fake_post(url, headers, json, timeout):
        seen.update(url=url, headers=headers, payload=json, timeout=timeout)
        return FakeResponse(200, {"choices": [{"message": {"content": " Use EUR. "}}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    client = FoundryChatClient(
        "https://example.services.ai.azure.com/", "gpt-4o-mini", api_key="k"
    )

    assert client.complete([{"role": "user", "content": "hi"}]) == "Use EUR."
    assert seen["headers"]["api-key"] == "k"
    assert seen["payload"]["temperature"] == 0.2
    assert "chat/completions" in seen["url"]


def test_model_client_raises_on_http_error_status(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: FakeResponse(503, {}))
    client = FoundryChatClient("https://example.services.ai.azure.com", "gpt-4o-mini", api_key="k")

    with pytest.raises(ModelError, match="HTTP 503"):
        client.complete([{"role": "user", "content": "hi"}])


def test_model_client_raises_on_network_error(monkeypatch):
    def boom(*args, **kwargs):
        raise httpx.ConnectError("no route")

    monkeypatch.setattr(httpx, "post", boom)
    client = FoundryChatClient("https://example.services.ai.azure.com", "gpt-4o-mini", api_key="k")

    with pytest.raises(ModelError, match="Model call failed"):
        client.complete([{"role": "user", "content": "hi"}])


def test_model_client_reports_credential_failure():
    client = FoundryChatClient(
        "https://example.services.ai.azure.com",
        "gpt-4o-mini",
        credential=FakeCredential(error=RuntimeError("no managed identity")),
    )

    with pytest.raises(ModelError, match="Entra ID token"):
        client.complete([{"role": "user", "content": "hi"}])


def test_model_client_rejects_empty_answer_and_missing_choices():
    client = FoundryChatClient(
        "https://example.services.ai.azure.com",
        "gpt-4o-mini",
        api_key="k",
        http_post=lambda url, headers, payload: {"choices": [{"message": {"content": "   "}}]},
    )
    with pytest.raises(ModelError, match="empty answer"):
        client.complete([{"role": "user", "content": "hi"}])

    client._http_post = lambda url, headers, payload: {"choices": []}
    with pytest.raises(ModelError, match="no answer text"):
        client.complete([{"role": "user", "content": "hi"}])


def test_build_messages_handles_missing_memory_and_knowledge():
    messages = build_messages("Which currency?", [])
    assert len(messages) == 2
    assert "- none" in messages[1]["content"]
    assert "Knowledge passages:\n- none" in messages[1]["content"]


def test_build_model_client_modes():
    assert build_model_client(Settings(answer_mode="deterministic", foundry_endpoint="https://x")) is None
    assert build_model_client(Settings(answer_mode="auto", foundry_endpoint="")) is None
    client = build_model_client(
        Settings(answer_mode="model", foundry_endpoint="https://x", foundry_deployment="gpt-4o-mini")
    )
    assert isinstance(client, FoundryChatClient)
    assert client.deployment == "gpt-4o-mini"

    with pytest.raises(ValueError, match="ECOSPHERE_ANSWER_MODE"):
        build_model_client(Settings(answer_mode="magic"))


# --- embeddings -------------------------------------------------------------


def test_cosine_similarity_handles_empty_mismatched_and_zero_vectors():
    assert cosine_similarity([], [1.0]) == 0.0
    assert cosine_similarity([1.0, 0.0], [1.0]) == 0.0
    assert cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 1.0


def test_deterministic_embedding_of_empty_text_is_a_zero_vector():
    vector = deterministic_embedding("", dimensions=16)
    assert vector == [0.0] * 16


def test_embedding_client_requires_endpoint():
    with pytest.raises(EmbeddingError, match="ECOSPHERE_FOUNDRY_ENDPOINT"):
        FoundryEmbeddingClient("", "text-embedding-3-small")


def test_embedding_client_uses_http_post_and_reports_http_errors(monkeypatch):
    monkeypatch.setattr(
        httpx, "post", lambda *a, **k: FakeResponse(200, {"data": [{"embedding": [1, 2]}]})
    )
    client = FoundryEmbeddingClient(
        "https://example.services.ai.azure.com", "text-embedding-3-small", api_key="k"
    )
    assert client.embed("hello") == [1.0, 2.0]

    monkeypatch.setattr(httpx, "post", lambda *a, **k: FakeResponse(429, {}))
    with pytest.raises(EmbeddingError, match="HTTP 429"):
        client.embed("hello")

    def boom(*args, **kwargs):
        raise httpx.ReadTimeout("slow")

    monkeypatch.setattr(httpx, "post", boom)
    with pytest.raises(EmbeddingError, match="Embedding call failed"):
        client.embed("hello")


def test_embedding_client_rejects_non_list_vector_and_reports_token_failure():
    client = FoundryEmbeddingClient(
        "https://example.services.ai.azure.com",
        "text-embedding-3-small",
        api_key="k",
        http_post=lambda url, headers, payload: {"data": [{"embedding": "not-a-list"}]},
    )
    with pytest.raises(EmbeddingError, match="empty vector"):
        client.embed("hello")

    client._http_post = lambda url, headers, payload: {"unexpected": True}
    with pytest.raises(EmbeddingError, match="no vector"):
        client.embed("hello")

    no_token = FoundryEmbeddingClient(
        "https://example.services.ai.azure.com",
        "text-embedding-3-small",
        credential=FakeCredential(error=RuntimeError("no identity")),
        http_post=lambda url, headers, payload: {},
    )
    with pytest.raises(EmbeddingError, match="Entra ID token"):
        no_token.embed("hello")


def test_build_embedding_client_modes():
    assert build_embedding_client(Settings(embedding_mode="off", foundry_endpoint="https://x")) is None
    assert build_embedding_client(Settings(embedding_mode="auto", foundry_endpoint="")) is None
    client = build_embedding_client(
        Settings(embedding_mode="model", foundry_endpoint="https://x", embedding_dimensions=256)
    )
    assert isinstance(client, FoundryEmbeddingClient)
    assert client.dimensions == 256

    with pytest.raises(ValueError, match="ECOSPHERE_EMBEDDING_MODE"):
        build_embedding_client(Settings(embedding_mode="magic"))


# --- knowledge --------------------------------------------------------------


def test_knowledge_client_requires_endpoint_and_index():
    with pytest.raises(KnowledgeError, match="ECOSPHERE_KNOWLEDGE_ENDPOINT"):
        SearchKnowledgeClient("", "ecosphere-policies")
    with pytest.raises(KnowledgeError, match="ECOSPHERE_KNOWLEDGE_INDEX"):
        SearchKnowledgeClient("https://example.search.windows.net", "")


def test_knowledge_client_uses_http_post_and_reports_http_errors(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: FakeResponse(200, {"value": []}))
    client = SearchKnowledgeClient(
        "https://example.search.windows.net", "ecosphere-policies", api_key="k"
    )
    assert client.search("expense") == []

    monkeypatch.setattr(httpx, "post", lambda *a, **k: FakeResponse(500, {}))
    with pytest.raises(KnowledgeError, match="HTTP 500"):
        client.search("expense")

    def boom(*args, **kwargs):
        raise httpx.ConnectError("no route")

    monkeypatch.setattr(httpx, "post", boom)
    with pytest.raises(KnowledgeError, match="Knowledge search failed"):
        client.search("expense")


def test_knowledge_client_uses_entra_bearer_and_reports_token_failure():
    seen: dict = {}

    def fake_post(url, headers, payload):
        seen.update(headers)
        return {"value": []}

    credential = FakeCredential(token="search-token")
    client = SearchKnowledgeClient(
        "https://example.search.windows.net",
        "ecosphere-policies",
        credential=credential,
        http_post=fake_post,
    )
    client.search("expense")
    assert seen["Authorization"] == "Bearer search-token"
    assert credential.scopes == ["https://search.azure.com/.default"]

    broken = SearchKnowledgeClient(
        "https://example.search.windows.net",
        "ecosphere-policies",
        credential=FakeCredential(error=RuntimeError("no identity")),
        http_post=fake_post,
    )
    with pytest.raises(KnowledgeError, match="Entra ID token"):
        broken.search("expense")


def test_knowledge_client_falls_back_to_remaining_text_and_limits_content():
    def fake_post(url, headers, payload):
        return {
            "value": [
                {"id": "doc-1", "heading": "Travel", "own_field": "x" * 1500},
                {"key": "doc-2", "body": "Take the train for short trips.", "source_url": "https://x"},
                {"title": "Empty", "@search.score": "high"},
                {"note": "No title or id here", "@search.score": 2},
            ]
        }

    client = SearchKnowledgeClient(
        "https://example.search.windows.net",
        "ecosphere-policies",
        api_key="k",
        http_post=fake_post,
    )
    hits = client.search("travel")

    assert [hit["id"] for hit in hits] == ["doc-1", "doc-2", "doc-4"]
    assert hits[0]["title"] == "Travel"
    assert hits[0]["content"].startswith("x" * 10) and len(hits[0]["content"]) == 1200
    assert hits[0]["score"] is None
    assert hits[1]["title"] == "doc-2"
    assert hits[1]["url"] == "https://x"
    assert hits[2]["title"] == "doc-4"
    assert hits[2]["content"] == "No title or id here"
    assert hits[2]["score"] == 2.0


def test_build_knowledge_client_returns_none_or_client():
    assert build_knowledge_client(Settings()) is None
    client = build_knowledge_client(
        Settings(
            knowledge_endpoint="https://example.search.windows.net/",
            knowledge_index="policies",
            knowledge_api_key="k",
        )
    )
    assert isinstance(client, SearchKnowledgeClient)
    assert client.endpoint == "https://example.search.windows.net"
    assert client.index == "policies"


# --- managed identity path (no key, no explicit credential) ------------------


def install_fake_identity(monkeypatch, token: str = "managed-identity-token") -> dict:
    """Put a fake azure.identity module in sys.modules so DefaultAzureCredential works."""
    import sys
    from types import ModuleType

    seen: dict = {}

    class FakeDefaultAzureCredential:
        def get_token(self, scope: str):
            seen["scope"] = scope
            return type("Token", (), {"token": token})()

    azure = ModuleType("azure")
    identity = ModuleType("azure.identity")
    identity.DefaultAzureCredential = FakeDefaultAzureCredential
    monkeypatch.setitem(sys.modules, "azure", azure)
    monkeypatch.setitem(sys.modules, "azure.identity", identity)
    return seen


def test_model_client_uses_default_credential_when_no_key_is_set(monkeypatch):
    seen_scope = install_fake_identity(monkeypatch)
    headers_seen: dict = {}

    def fake_post(url, headers, payload):
        headers_seen.update(headers)
        return {"choices": [{"message": {"content": "ok"}}]}

    client = FoundryChatClient(
        "https://example.services.ai.azure.com", "gpt-4o-mini", http_post=fake_post
    )
    assert client.complete([{"role": "user", "content": "hi"}]) == "ok"
    assert headers_seen["Authorization"] == "Bearer managed-identity-token"
    assert seen_scope["scope"] == "https://ai.azure.com/.default"


def test_embedding_client_uses_default_credential_when_no_key_is_set(monkeypatch):
    seen_scope = install_fake_identity(monkeypatch)
    headers_seen: dict = {}

    def fake_post(url, headers, payload):
        headers_seen.update(headers)
        return {"data": [{"embedding": [0.5, 0.5]}]}

    client = FoundryEmbeddingClient(
        "https://example.services.ai.azure.com", "text-embedding-3-small", http_post=fake_post
    )
    assert client.embed("hello") == [0.5, 0.5]
    assert headers_seen["Authorization"] == "Bearer managed-identity-token"
    assert seen_scope["scope"] == "https://ai.azure.com/.default"


def test_knowledge_client_uses_default_credential_when_no_key_is_set(monkeypatch):
    seen_scope = install_fake_identity(monkeypatch)
    headers_seen: dict = {}

    def fake_post(url, headers, payload):
        headers_seen.update(headers)
        return {"value": []}

    client = SearchKnowledgeClient(
        "https://example.search.windows.net", "ecosphere-policies", http_post=fake_post
    )
    assert client.search("expense") == []
    assert headers_seen["Authorization"] == "Bearer managed-identity-token"
    assert seen_scope["scope"] == "https://search.azure.com/.default"
