"""Phase 2 tests: extraction, harness turn, audit endpoint, eval endpoint."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.extraction import extract
from app.main import create_app
from app.models import MemoryType
from app.service import MemoryService
from app.store import InMemoryStore

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}


def make_client() -> TestClient:
    return TestClient(create_app(service=MemoryService(InMemoryStore())))


def turn(client: TestClient, message: str, session_id: str | None = None) -> dict:
    body = {"message": message}
    if session_id:
        body["session_id"] = session_id
    response = client.post("/v1/memory/turn", headers=HEADERS, json=body)
    assert response.status_code == 200, response.text
    return response.json()


# --- extraction -------------------------------------------------------------


def test_extract_preference_becomes_profile_with_slot():
    intents = extract("I prefer EUR currency and short answers.")
    assert len(intents) == 1
    assert intents[0].kind == "remember"
    assert intents[0].type == MemoryType.profile
    assert intents[0].key == "currency"


def test_extract_explicit_remember():
    intents = extract("Remember that my name is Natwar.")
    assert intents and intents[0].content == "my name is Natwar."


def test_extract_procedure_wording():
    intents = extract("To review a pull request, check test coverage first, then new dependencies.")
    assert intents and intents[0].type == MemoryType.procedure
    assert intents[0].key == "review_pull_request"


def test_extract_forget_request():
    intents = extract("Forget my currency preference")
    assert intents[0].kind == "forget"
    assert intents[0].key == "currency"


def test_extract_forget_everything():
    intents = extract("forget everything")
    assert intents[0].kind == "forget"
    assert intents[0].content == "*"


def test_extract_question_has_no_intent():
    assert extract("Which currency should I use?") == []


# --- harness turn -----------------------------------------------------------


def test_turn_remembers_then_new_session_recalls():
    client = make_client()

    first = turn(client, "I prefer EUR currency and short answers.", session_id="s1")
    assert len(first["remembered"]) == 1
    assert first["remembered"][0]["key"] == "currency"
    assert [s["key"] for s in first["steps"]] == ["receive", "extract", "remember", "recall", "answer"]

    second = turn(client, "Which currency should I use?", session_id="s2")
    assert second["remembered"] == []
    keys = [hit["item"]["key"] for hit in second["recalled"]]
    assert "currency" in keys
    assert "EUR" in second["answer"]


def test_turn_supersedes_old_value():
    client = make_client()
    turn(client, "I prefer EUR currency.")
    result = turn(client, "I prefer USD currency.")
    active = client.get("/v1/memory/items", headers=HEADERS).json()
    assert [item["content"] for item in active] == ["I prefer USD currency."]
    assert "superseded" in result["answer"].lower() or "superseded" in result["steps"][2]["detail"]

    recall = turn(client, "Which currency should I use?")
    assert "USD" in recall["answer"]
    assert "EUR" not in recall["answer"]


def test_turn_forgets_key_and_audits():
    client = make_client()
    turn(client, "I prefer EUR currency.")
    result = turn(client, "Forget my currency preference")
    assert result["forgotten"] == 1
    assert "forgot 1" in result["answer"].lower() or "forgot 1" in result["steps"][2]["detail"].lower()

    recall = turn(client, "Which currency should I use?")
    assert recall["recalled"] == []

    events = client.get("/v1/memory/audit", headers=HEADERS).json()
    assert any(event["event"] == "memory.forget" and event.get("deleted") == 1 for event in events)


def test_turn_refuses_secret_and_audits():
    client = make_client()
    result = turn(client, "password=hunter2")
    assert result["rejected"]
    assert result["remembered"] == []
    assert "secret" in result["answer"].lower()
    events = client.get("/v1/memory/audit", headers=HEADERS).json()
    assert any(event["event"] == "memory.remember.rejected" for event in events)


def test_turn_procedure_is_recalled_next_time():
    client = make_client()
    turn(client, "To review a pull request, check test coverage first, then new dependencies.")
    result = turn(client, "Help me review a pull request")
    assert any(hit["item"]["type"] == "procedure" for hit in result["recalled"])


def test_turn_empty_message_is_rejected():
    response = make_client().post("/v1/memory/turn", headers=HEADERS, json={"message": "   "})
    assert response.status_code in (400, 422)


def test_audit_is_tenant_scoped():
    client = make_client()
    turn(client, "I prefer EUR currency.")
    other = {"X-Ecosphere-Tenant": "fabrikam", "X-Ecosphere-User": "u_482"}
    assert client.get("/v1/memory/audit", headers=other).json() == []


# --- evals endpoint ---------------------------------------------------------


def test_evals_endpoint_runs_golden_set():
    body = make_client().post("/v1/evals/run").json()
    assert body["total"] >= 6
    assert body["gate"] == "pass"
    assert body["accuracy"] == 1.0
    assert body["stale_violations"] == 0
    assert all(result["passed"] for result in body["results"])
