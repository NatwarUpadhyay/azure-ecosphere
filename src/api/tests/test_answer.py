"""Model answer seam tests: Foundry client, harness use, fallback, health."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.answer import FoundryChatClient, ModelError, build_messages
from app.config import Settings
from app.harness import run_turn
from app.main import VERSION, create_app
from app.models import MemoryItem, MemoryType, RecallHit
from app.service import MemoryService
from app.store import InMemoryStore

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}


class FakeModel:
    """Records the messages it gets and returns a fixed answer or raises."""

    deployment = "gpt-4o-mini"

    def __init__(self, answer: str = "Model answer.", error: Exception | None = None) -> None:
        self.answer = answer
        self.error = error
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        if self.error:
            raise self.error
        return self.answer


# --- Foundry client ---------------------------------------------------------


def test_foundry_client_sends_key_and_reads_answer():
    seen: dict = {}

    def fake_post(url, headers, payload):
        seen.update(url=url, headers=headers, payload=payload)
        return {"choices": [{"message": {"content": "  EUR.  "}}]}

    client = FoundryChatClient(
        "https://example.services.ai.azure.com/",
        "gpt-4o-mini",
        api_key="test-key",
        http_post=fake_post,
    )
    text = client.complete([{"role": "user", "content": "hi"}])

    assert text == "EUR."
    assert seen["url"] == (
        "https://example.services.ai.azure.com/openai/deployments/gpt-4o-mini"
        "/chat/completions?api-version=2024-10-21"
    )
    assert seen["headers"]["api-key"] == "test-key"
    assert "Authorization" not in seen["headers"]


def test_foundry_client_uses_entra_bearer_when_no_key():
    seen: dict = {}

    class FakeCredential:
        def get_token(self, scope):
            seen["scope"] = scope

            class Token:
                token = "entra-token"

            return Token()

    def fake_post(url, headers, payload):
        seen["headers"] = headers
        return {"choices": [{"message": {"content": "ok"}}]}

    client = FoundryChatClient(
        "https://example.cognitiveservices.azure.com",
        "gpt-4o-mini",
        credential=FakeCredential(),
        http_post=fake_post,
    )
    assert client.complete([{"role": "user", "content": "hi"}]) == "ok"
    assert seen["headers"]["Authorization"] == "Bearer entra-token"
    assert "api-key" not in seen["headers"]
    assert seen["scope"] == "https://ai.azure.com/.default"


def test_foundry_client_bad_response_raises_model_error():
    client = FoundryChatClient(
        "https://example.services.ai.azure.com",
        "gpt-4o-mini",
        api_key="k",
        http_post=lambda url, headers, payload: {"choices": []},
    )
    with pytest.raises(ModelError):
        client.complete([{"role": "user", "content": "hi"}])


def test_foundry_client_requires_endpoint():
    with pytest.raises(ModelError):
        FoundryChatClient("", "gpt-4o-mini")


# --- harness with a model ---------------------------------------------------


def test_turn_uses_model_for_recall_answer():
    service = MemoryService(InMemoryStore())
    run_turn(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message="I prefer EUR currency.",
    )
    model = FakeModel(answer="You prefer EUR currency.")

    result = run_turn(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message="Which currency should I use?",
        model=model,
    )

    assert result["answer"] == "You prefer EUR currency."
    assert result["answer_source"] == "model"
    assert result["answer_model"] == "gpt-4o-mini"
    assert result["recalled"]
    # The recalled fact is in the prompt the model gets.
    assert "EUR" in model.calls[0][1]["content"]
    assert "Which currency should I use?" in model.calls[0][1]["content"]
    assert result["steps"][-1]["detail"].startswith("Reply written by the Foundry model")


def test_turn_falls_back_when_model_fails():
    service = MemoryService(InMemoryStore())
    run_turn(service, tenant_id="contoso", user_id="u_482", message="I prefer EUR currency.")
    model = FakeModel(error=ModelError("HTTP 503"))

    result = run_turn(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message="Which currency should I use?",
        model=model,
    )

    assert result["answer_source"] == "model_fallback"
    assert result["answer_model"] is None
    assert "EUR" in result["answer"]
    assert "Model call failed (ModelError)" in result["steps"][-1]["detail"]


def test_turn_write_does_not_call_model():
    service = MemoryService(InMemoryStore())
    model = FakeModel()

    result = run_turn(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message="I prefer EUR currency.",
        model=model,
    )

    assert result["answer_source"] == "deterministic"
    assert model.calls == []


def test_turn_secret_refusal_does_not_call_model():
    service = MemoryService(InMemoryStore())
    model = FakeModel()

    result = run_turn(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message="password=hunter2",
        model=model,
    )

    assert result["rejected"]
    assert result["answer_source"] == "deterministic"
    assert model.calls == []


def test_build_messages_lists_memory():
    item = MemoryItem(
        id="mem_" + "a" * 20,
        tenant_id="contoso",
        user_id="u_482",
        type=MemoryType.profile,
        key="currency",
        content="User prefers EUR currency.",
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
    )
    messages = build_messages("Which currency?", [RecallHit(item=item, score=0.9)])

    assert messages[0]["role"] == "system"
    assert "[profile/currency]" in messages[1]["content"]
    assert "User prefers EUR currency." in messages[1]["content"]


# --- settings and API -------------------------------------------------------


def test_settings_default_to_auto_without_model():
    from app.answer import build_model_client

    assert build_model_client(Settings()) is None
    assert build_model_client(Settings(answer_mode="deterministic", foundry_endpoint="https://x")) is None
    client = build_model_client(
        Settings(foundry_endpoint="https://x.services.ai.azure.com", foundry_api_key="k")
    )
    assert isinstance(client, FoundryChatClient)
    assert client.deployment == "gpt-4o-mini"
    with pytest.raises(ValueError):
        build_model_client(Settings(answer_mode="bogus"))


def test_healthz_reports_answer_mode_and_turn_has_source():
    client = TestClient(create_app(service=MemoryService(InMemoryStore())))
    health = client.get("/healthz").json()
    assert health["version"] == VERSION
    assert health["answer_mode"] == "deterministic"

    response = client.post(
        "/v1/memory/turn", headers=HEADERS, json={"message": "Which currency should I use?"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["answer_source"] == "deterministic"
    assert body["answer_model"] is None
