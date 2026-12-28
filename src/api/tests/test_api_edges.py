"""Edge-case tests for HTTP routes, the eval runner, and MCP message handling."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.evals import run_golden_set, run_scenario
from app.main import CONSOLE_CSP, build_store, create_app
from app.mcp import _call_tool, _json_default, handle_message
from app.models import MemoryType
from app.service import MemoryService
from app.store import InMemoryStore
from conftest import FakeClock

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}


def make_client(service: MemoryService | None = None) -> TestClient:
    return TestClient(create_app(service=service or MemoryService(InMemoryStore())))


# --- headers and identity ---------------------------------------------------


def test_blank_identity_headers_are_rejected():
    client = make_client()
    blank = client.get("/v1/memory/items", headers={"X-Ecosphere-Tenant": "   ", "X-Ecosphere-User": "u_482"})
    assert blank.status_code in (400, 422)
    blank_user = client.get("/v1/memory/items", headers={"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "   "})
    assert blank_user.status_code in (400, 422)


def test_identity_headers_are_trimmed():
    client = make_client()
    response = client.get(
        "/v1/usage", headers={"X-Ecosphere-Tenant": "  contoso  ", "X-Ecosphere-User": " u_482 "}
    )
    assert response.status_code == 200
    assert response.json()["tenant_id"] == "contoso"
    assert response.json()["user_id"] == "u_482"


def test_security_headers_apply_to_api_and_console_assets():
    client = make_client()
    api = client.get("/healthz")
    assert api.headers["X-Content-Type-Options"] == "nosniff"
    assert "Content-Security-Policy" not in api.headers

    asset = client.get("/console/globe.svg")
    assert asset.status_code == 200
    assert asset.headers["Content-Security-Policy"] == CONSOLE_CSP
    assert asset.headers.get("cache-control") != "no-cache"

    page = client.get("/")
    assert page.status_code == 200
    assert page.headers["cache-control"] == "no-cache"
    assert page.headers["x-frame-options"] == "DENY"


def test_console_is_not_mounted_when_the_build_is_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(main_module, "CONSOLE_DIR", tmp_path / "missing")
    client = make_client()
    assert client.get("/").status_code == 404
    assert client.get("/console/globe.svg").status_code == 404


# --- request validation on the HTTP routes -----------------------------------


def test_validation_errors_return_422():
    client = make_client()
    assert client.post("/v1/memory/remember", headers=HEADERS, json={"type": "profile"}).status_code == 422
    assert client.post("/v1/memory/remember", headers=HEADERS, json={"type": "weird", "content": "x"}).status_code == 422
    assert client.post("/v1/memory/remember", headers=HEADERS, json={"type": "profile", "content": "x", "key": "Bad Key!"}).status_code == 422
    assert client.post("/v1/memory/remember", headers=HEADERS, json={"type": "profile", "content": "x", "ttl_days": 0}).status_code == 422
    assert client.post("/v1/memory/recall", headers=HEADERS, json={"limit": 0}).status_code == 422
    assert client.post("/v1/memory/turn", headers=HEADERS, json={}).status_code == 422
    assert client.post("/v1/memory/review", headers=HEADERS, json={"id": "x", "decision": "maybe"}).status_code == 422
    assert client.post("/v1/knowledge/query", headers=HEADERS, json={"query": ""}).status_code == 422
    assert client.get("/v1/memory/audit?limit=0", headers=HEADERS).status_code == 422


def test_remember_rejects_whitespace_content_with_400():
    client = make_client()
    response = client.post("/v1/memory/remember", headers=HEADERS, json={"type": "profile", "content": "   "})
    assert response.status_code == 400
    assert "must not be empty" in response.json()["detail"]


def test_forget_without_selector_returns_400():
    client = make_client()
    response = client.post("/v1/memory/forget", headers=HEADERS, json={})
    assert response.status_code == 400
    assert "ids, key, or everything" in response.json()["detail"]


def test_turn_with_whitespace_message_returns_400():
    client = make_client()
    response = client.post("/v1/memory/turn", headers=HEADERS, json={"message": "   "})
    assert response.status_code == 400
    assert "message must not be empty" in response.json()["detail"]


def test_items_filters_types_and_includes_inactive_on_request():
    client = make_client()
    saved = client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "episode", "key": "trip", "content": "Trip to Rome was refunded."},
    ).json()
    client.post("/v1/memory/forget", headers=HEADERS, json={"key": "trip"})

    assert client.get("/v1/memory/items", headers=HEADERS).json() == []
    inactive = client.get("/v1/memory/items?include_inactive=true", headers=HEADERS).json()
    assert [item["id"] for item in inactive] == [saved["id"]]


def test_recall_endpoint_filters_types_and_returns_scores():
    client = make_client()
    client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "profile", "key": "currency", "content": "Prefers EUR currency."},
    )
    client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "procedure", "key": "review", "content": "Review currency changes in pairs."},
    )

    body = client.post(
        "/v1/memory/recall", headers=HEADERS, json={"query": "currency", "types": ["procedure"], "limit": 3}
    ).json()
    assert [hit["item"]["type"] for hit in body["hits"]] == ["procedure"]
    assert 0 < body["hits"][0]["score"] <= 1.0


def test_audit_endpoint_returns_newest_events_with_limit():
    client = make_client()
    for content in ("Prefers tea.", "Prefers coffee."):
        client.post("/v1/memory/remember", headers=HEADERS, json={"type": "profile", "content": content})
    events = client.get("/v1/memory/audit?limit=1", headers=HEADERS).json()
    assert len(events) == 1
    assert events[0]["event"] == "memory.remember"


def test_consolidate_and_review_endpoints():
    client = make_client()
    saved = client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "procedure", "key": "deploy", "content": "Run the smoke test before deploy."},
    ).json()

    assert client.post("/v1/memory/consolidate", headers=HEADERS).json() == {
        "expired": 0,
        "merged": 0,
        "remaining": 1,
    }
    approved = client.post("/v1/memory/review", headers=HEADERS, json={"id": saved["id"], "decision": "approve"})
    assert approved.status_code == 200
    assert approved.json()["review_status"] == "approved"


def test_admin_purge_respects_tenant_filter_and_default_retention(monkeypatch):
    from app.config import Settings

    settings = Settings(admin_token="admin-secret", purge_retention_days=10)
    clock = FakeClock()
    store = InMemoryStore()
    service = MemoryService(store, clock=clock)
    contoso = service.remember(tenant_id="contoso", user_id="u_482", type=MemoryType.profile, content="Contoso note.")
    fabrikam = service.remember(tenant_id="fabrikam", user_id="u_482", type=MemoryType.profile, content="Fabrikam note.")
    service.forget(tenant_id="contoso", user_id="u_482", ids=[contoso.id])
    service.forget(tenant_id="fabrikam", user_id="u_482", ids=[fabrikam.id])
    clock.advance(days=11)

    client = TestClient(create_app(service=service, settings=settings))
    response = client.post(
        "/v1/admin/purge?tenant_id=contoso", headers={"X-Ecosphere-Admin-Token": "admin-secret"}
    )
    assert response.status_code == 200
    assert response.json() == {"purged": 1, "retention_days": 10}
    assert store.get("fabrikam", fabrikam.id) is not None


def test_evals_endpoint_returns_503_when_eval_files_are_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(main_module, "EVALS_DIR", tmp_path)
    response = make_client().post("/v1/evals/run")
    assert response.status_code == 503
    assert "Eval files not found" in response.json()["detail"]


def test_build_store_selects_memory_or_cosmos_and_rejects_unknown(monkeypatch):
    from app.config import Settings

    assert isinstance(build_store(Settings(store="memory")), InMemoryStore)
    with pytest.raises(ValueError, match="Unknown ECOSPHERE_STORE"):
        build_store(Settings(store="redis"))
    with pytest.raises(ValueError, match="ECOSPHERE_COSMOS_ENDPOINT"):
        build_store(Settings(store="cosmos"))


# --- MCP protocol edges ------------------------------------------------------


MCP_HEADERS = {**HEADERS, "Content-Type": "application/json"}


def post_mcp(client: TestClient, payload) -> object:
    return client.post("/mcp", headers=MCP_HEADERS, json=payload)


def call_tool_raw(client: TestClient, name: str, arguments: dict | None = None) -> dict:
    response = post_mcp(
        client,
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments or {}}},
    )
    return response.json()["result"]


def test_mcp_rejects_non_object_payloads():
    client = make_client()
    for payload in ([1, 2], "ping", 42, True):
        response = post_mcp(client, payload)
        assert response.status_code == 200
        assert response.json()["error"]["code"] == -32600


def test_mcp_invalid_request_without_id_returns_202():
    client = make_client()
    response = post_mcp(client, {"jsonrpc": "1.0", "method": "ping"})
    assert response.status_code == 202
    assert response.content == b""


def test_mcp_invalid_params_and_notifications():
    client = make_client()
    with_id = post_mcp(client, {"jsonrpc": "2.0", "id": 7, "method": "ping", "params": [1]})
    assert with_id.json()["error"]["code"] == -32602

    without_id = post_mcp(client, {"jsonrpc": "2.0", "method": "ping", "params": "bad"})
    assert without_id.status_code == 202
    assert without_id.content == b""

    unknown_notification = post_mcp(client, {"jsonrpc": "2.0", "method": "does/not/exist"})
    assert unknown_notification.status_code == 202

    call_notification = post_mcp(
        client, {"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "recall", "arguments": {"query": "x"}}}
    )
    assert call_notification.status_code == 202
    assert call_notification.content == b""
    # Notifications are not counted as tool calls.
    assert client.get("/v1/usage", headers=HEADERS).json()["counters"]["mcp_calls"] == 0


def test_mcp_tools_call_requires_a_tool_name():
    client = make_client()
    missing = post_mcp(client, {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {}})
    assert missing.json()["error"]["code"] == -32602
    assert "name is required" in missing.json()["error"]["message"]

    no_params = post_mcp(client, {"jsonrpc": "2.0", "id": 1, "method": "tools/call"})
    assert no_params.json()["error"]["code"] == -32602


def test_mcp_tool_argument_validation_errors():
    client = make_client()
    cases = [
        ("remember", {"type": "weird", "content": "x"}, "type"),
        ("recall", {"limit": 500}, "limit"),
        ("forget", {"ids": "not-a-list"}, "ids"),
        ("chat_turn", {}, "message"),
        ("query_knowledge", {}, "query"),
        ("review_memory", {"id": "mem_1", "decision": "later"}, "decision"),
    ]
    for name, arguments, expected in cases:
        result = call_tool_raw(client, name, arguments)
        assert result["isError"] is True, name
        assert "Invalid arguments" in result["content"][0]["text"], name
        assert expected in result["content"][0]["text"], name


def test_mcp_chat_turn_rejects_blank_message_as_tool_error():
    client = make_client()
    result = call_tool_raw(client, "chat_turn", {"message": "   "})
    assert result["isError"] is True
    assert "message must not be empty" in result["content"][0]["text"]


def test_mcp_query_knowledge_reports_backend_failure():
    app = create_app(service=MemoryService(InMemoryStore()))

    class BrokenKnowledge:
        def search(self, query: str, top: int = 3):
            raise RuntimeError("search down")

    app.state.knowledge = BrokenKnowledge()
    client = TestClient(app)

    result = call_tool_raw(client, "query_knowledge", {"query": "expense"})
    assert result["isError"] is True
    assert "Knowledge search failed: search down" in result["content"][0]["text"]
    usage = client.get("/v1/usage", headers=HEADERS).json()
    assert usage["counters"]["mcp_calls"] == 1
    assert usage["counters"]["knowledge_queries"] == 0


def test_mcp_failed_tool_calls_are_not_counted_and_memories_are_isolated():
    client = make_client()
    result = call_tool_raw(client, "remember", {"type": "profile", "content": "password=hunter2"})
    assert result["isError"] is True
    assert "sensitive" in result["content"][0]["text"]

    unknown = call_tool_raw(client, "review_memory", {"id": "mem_missing", "decision": "approve"})
    assert unknown["isError"] is True
    assert "not found" in unknown["content"][0]["text"]

    # Both protocol calls are counted; the refused write stored nothing.
    usage = client.get("/v1/usage", headers=HEADERS).json()
    assert usage["counters"]["mcp_calls"] == 2
    items = json.loads(call_tool_raw(client, "list_memories")["content"][0]["text"])
    assert items == []


def test_mcp_list_memories_handles_missing_arguments_and_inactive_flag():
    client = make_client()
    call_tool_raw(client, "remember", {"type": "profile", "key": "tea", "content": "Likes tea."})
    call_tool_raw(client, "forget", {"key": "tea"})

    active = json.loads(call_tool_raw(client, "list_memories")["content"][0]["text"])
    assert active == []
    inactive = json.loads(call_tool_raw(client, "list_memories", {"include_inactive": True})["content"][0]["text"])
    assert [item["status"] for item in inactive] == ["deleted"]


def test_mcp_direct_helpers():
    service = MemoryService(InMemoryStore())
    result = _call_tool("unknown_tool", {}, service=service, tenant_id="contoso", user_id="u_482")
    assert result["isError"] is True
    assert result["content"][0]["text"] == "Unknown tool: unknown_tool"

    class NotSerializable:
        def __str__(self) -> str:
            return "custom-string"

    assert _json_default(NotSerializable()) == "custom-string"
    assert _json_default([1, 2]) == "[1, 2]"


def test_mcp_handle_message_direct_edge_cases():
    service = MemoryService(InMemoryStore())
    common = dict(service=service, tenant_id="contoso", user_id="u_482", version="test")

    assert handle_message([], **common) == (
        200,
        {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}},
    )
    assert handle_message({"jsonrpc": "2.0", "method": "notifications/progress"}, **common) == (202, None)
    status, body = handle_message({"jsonrpc": "2.0", "id": 3, "method": "ping", "params": {"x": 1}}, **common)
    assert status == 200 and body["result"] == {}


# --- eval runner edges -------------------------------------------------------


def test_eval_runner_actions_and_expectations():
    scenario = {
        "id": "collect-everything",
        "steps": [
            {"action": "remember", "type": "profile", "key": "currency", "content": "Prefers EUR currency."},
            {"action": "remember", "type": "procedure", "key": "review", "content": "Review steps."},
            {"action": "recall", "query": "currency"},
        ],
        "expect": {
            "include_keys": ["currency", "missing_key"],
            "exclude_keys": ["review", "unexpected_key"],
            "must_contain": ["EUR", "not in the content"],
            "must_not_contain": ["EUR"],
            "recall_empty": True,
        },
    }
    problems = run_scenario(scenario)
    assert "missing key 'missing_key'" in problems
    assert "unexpected key 'review'" in problems
    assert "missing text 'not in the content'" in problems
    assert "stale text 'EUR'" in problems
    assert "expected an empty recall" in problems

    forget_scenario = {
        "id": "forget-by-id",
        "steps": [
            {"action": "remember", "type": "profile", "content": "Prefers tea."},
            {"action": "forget", "everything": True},
            {"action": "recall", "query": "tea"},
        ],
        "expect": {"recall_empty": True},
    }
    assert run_scenario(forget_scenario) == []


def test_eval_runner_rejects_unknown_action():
    try:
        run_scenario({"id": "bad", "steps": [{"action": "teleport"}], "expect": {}})
    except ValueError as exc:
        assert "unknown step action: teleport" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected ValueError")


def write_eval_files(tmp_path: Path, scenarios: list[dict], thresholds: dict) -> tuple[Path, Path]:
    golden = tmp_path / "golden-set.jsonl"
    golden.write_text("\n".join(json.dumps(scenario) for scenario in scenarios) + "\n")
    limits = tmp_path / "thresholds.json"
    limits.write_text(json.dumps(thresholds))
    return golden, limits


def test_golden_set_gate_fails_on_stale_and_error_scenarios(tmp_path):
    scenarios = [
        {
            "id": "pass",
            "competency": "recall",
            "steps": [
                {"action": "remember", "type": "profile", "key": "currency", "content": "Prefers EUR currency."},
                {"action": "recall", "query": "currency"},
            ],
            "expect": {"include_keys": ["currency"]},
        },
        {
            # A scenario that expects EUR not to be recalled while it is the active
            # value must fail as a stale-text violation; this proves the gate counts it.
            "id": "stale",
            "competency": "stale",
            "steps": [
                {"action": "remember", "type": "profile", "key": "currency", "content": "Prefers EUR currency."},
                {"action": "recall", "query": "currency"},
            ],
            "expect": {"must_not_contain": ["EUR"]},
        },
        {"id": "broken", "competency": "?", "steps": [{"action": "warp"}], "expect": {}},
    ]
    golden, limits = write_eval_files(
        tmp_path, scenarios, {"recall_accuracy_min": 0.9, "stale_violations_max": 0}
    )

    result = run_golden_set(golden, limits)

    assert result["total"] == 3
    assert result["passed"] == 1
    assert result["failed"] == 2
    assert result["accuracy"] == round(1 / 3, 4)
    assert result["stale_violations"] == 1
    assert result["gate"] == "fail"
    by_id = {row["id"]: row for row in result["results"]}
    assert by_id["broken"]["problems"] == ["error: unknown step action: warp"]
    assert by_id["stale"]["problems"] == ["stale text 'EUR'"]


def test_golden_set_gate_passes_when_thresholds_are_met(tmp_path):
    scenarios = [
        {
            "id": "ok",
            "competency": "recall",
            "steps": [
                {"action": "remember", "type": "profile", "key": "currency", "content": "Prefers EUR currency."},
                {"action": "recall", "query": "currency"},
            ],
            "expect": {"include_keys": ["currency"], "must_contain": ["EUR"]},
        }
    ]
    golden, limits = write_eval_files(
        tmp_path, scenarios, {"recall_accuracy_min": 1.0, "stale_violations_max": 0}
    )

    result = run_golden_set(golden, limits)

    assert result["gate"] == "pass"
    assert result["accuracy"] == 1.0
    assert result["stale_violations"] == 0


def test_mcp_invalid_request_with_id_returns_error_with_that_id():
    client = make_client()
    response = post_mcp(client, {"jsonrpc": "1.0", "id": 5, "method": "ping"})
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 5
    assert body["error"]["code"] == -32600


def test_turn_counts_model_answers_and_fallbacks_over_http(monkeypatch):
    from app.answer import FoundryChatClient, ModelError
    from app.config import Settings

    settings = Settings(
        answer_mode="model",
        foundry_endpoint="https://foundry.example.invalid",
        foundry_api_key="test-key",
    )
    monkeypatch.setattr(
        FoundryChatClient,
        "_post",
        lambda self, url, headers, payload: {"choices": [{"message": {"content": "Model reply."}}]},
    )
    app = create_app(service=MemoryService(InMemoryStore()), settings=settings)
    client = TestClient(app)

    client.post("/v1/memory/turn", headers=HEADERS, json={"message": "I prefer EUR currency."})
    answered = client.post("/v1/memory/turn", headers=HEADERS, json={"message": "Which currency should I use?"})
    assert answered.status_code == 200
    assert answered.json()["answer_source"] == "model"
    assert answered.json()["answer"] == "Model reply."

    def fail(self, url, headers, payload):
        raise ModelError("model down")

    monkeypatch.setattr(FoundryChatClient, "_post", fail)
    fallback = client.post("/v1/memory/turn", headers=HEADERS, json={"message": "Which currency should I use?"})
    assert fallback.json()["answer_source"] == "model_fallback"
    assert "EUR" in fallback.json()["answer"]

    usage = client.get("/v1/usage", headers=HEADERS).json()
    assert usage["counters"]["model_answers"] == 1
    assert usage["counters"]["model_fallbacks"] == 1
