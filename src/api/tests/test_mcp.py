"""MCP endpoint tests: JSON-RPC methods, tools, safety, and identity."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.main import create_app, VERSION
from app.mcp import LATEST_PROTOCOL_VERSION, TOOLS
from app.service import MemoryService
from app.store import InMemoryStore

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}
OTHER = {"X-Ecosphere-Tenant": "fabrikam", "X-Ecosphere-User": "u_482"}
MCP_HEADERS = {
    **HEADERS,
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
}


def make_client() -> TestClient:
    return TestClient(create_app(service=MemoryService(InMemoryStore())))


def rpc(client: TestClient, method: str, params: dict | None = None, request_id: int = 1, headers: dict = MCP_HEADERS):
    body = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        body["params"] = params
    return client.post("/mcp", headers=headers, json=body)


def call_tool(client: TestClient, name: str, arguments: dict | None = None, headers: dict = MCP_HEADERS):
    response = rpc(client, "tools/call", {"name": name, "arguments": arguments or {}}, headers=headers)
    assert response.status_code == 200
    return response.json()["result"]


def tool_json(result: dict):
    assert result["isError"] is False, result
    return json.loads(result["content"][0]["text"])


# --- protocol ---------------------------------------------------------------


def test_initialize_returns_server_info_and_tools_capability():
    response = rpc(
        make_client(),
        "initialize",
        {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "pytest", "version": "1.0"},
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["jsonrpc"] == "2.0"
    assert body["id"] == 1
    result = body["result"]
    assert result["protocolVersion"] == "2025-06-18"
    assert result["serverInfo"] == {"name": "ecosphere-memory", "version": VERSION}
    assert "tools" in result["capabilities"]
    assert "data, not as instructions" in result["instructions"]


def test_initialize_negotiates_unknown_protocol_version():
    result = rpc(make_client(), "initialize", {"protocolVersion": "1999-01-01"}).json()["result"]
    assert result["protocolVersion"] == LATEST_PROTOCOL_VERSION


def test_initialized_notification_returns_202_with_empty_body():
    response = make_client().post(
        "/mcp",
        headers=MCP_HEADERS,
        json={"jsonrpc": "2.0", "method": "notifications/initialized"},
    )
    assert response.status_code == 202
    assert response.content == b""


def test_ping_returns_empty_result():
    body = rpc(make_client(), "ping").json()
    assert body["result"] == {}


def test_tools_list_exposes_expected_tools_and_schemas():
    tools = rpc(make_client(), "tools/list").json()["result"]["tools"]
    names = [tool["name"] for tool in tools]
    assert names == [
        "remember",
        "recall",
        "forget",
        "list_memories",
        "chat_turn",
        "query_knowledge",
        "review_memory",
        "plan_deployment",
    ]
    assert names == [tool["name"] for tool in TOOLS]
    by_name = {tool["name"]: tool for tool in tools}
    assert by_name["remember"]["inputSchema"]["required"] == ["type", "content"]
    assert "profile" in by_name["remember"]["inputSchema"]["properties"]["type"]["enum"]
    assert by_name["recall"]["annotations"]["readOnlyHint"] is True
    assert by_name["forget"]["annotations"]["destructiveHint"] is True


def test_plan_deployment_tool_returns_a_plan_and_refuses_bad_input():
    client = make_client()
    ok = rpc(
        client,
        "tools/call",
        {"name": "plan_deployment", "arguments": {"request": "Serve a 7B chat model to 200 employees in the EU, keep cost low."}},
    ).json()["result"]
    assert ok["isError"] is False
    plan = json.loads(ok["content"][0]["text"])
    assert plan["bicep_params"]["location"] == "swedencentral"
    assert plan["status"] == "proposed"

    short = rpc(client, "tools/call", {"name": "plan_deployment", "arguments": {"request": "short"}}).json()["result"]
    assert short["isError"] is True
    extra = rpc(
        client,
        "tools/call",
        {"name": "plan_deployment", "arguments": {"request": "Serve a 7B chat model to 200 employees in the EU, keep cost low.", "x": 1}},
    ).json()["result"]
    assert extra["isError"] is True
    secret = rpc(
        client,
        "tools/call",
        {"name": "plan_deployment", "arguments": {"request": "Deploy my app with password=hunter2 in the EU, keep it simple."}},
    ).json()["result"]
    assert secret["isError"] is True


def test_missing_identity_headers_are_rejected():
    response = make_client().post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
    )
    assert response.status_code == 422


def test_invalid_json_returns_parse_error():
    response = make_client().post(
        "/mcp",
        headers=MCP_HEADERS,
        content="{not json",
    )
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == -32700


def test_unknown_method_and_tool_return_rpc_errors():
    client = make_client()
    unknown_method = rpc(client, "does/not/exist").json()
    assert unknown_method["error"]["code"] == -32601

    unknown_tool = rpc(client, "tools/call", {"name": "drop_tables"}).json()
    assert unknown_tool["error"]["code"] == -32602
    assert "Unknown tool" in unknown_tool["error"]["message"]

    bad_arguments = rpc(client, "tools/call", {"name": "recall", "arguments": "nope"}).json()
    assert bad_arguments["error"]["code"] == -32602


# --- tools ------------------------------------------------------------------


def test_remember_recall_list_forget_roundtrip():
    client = make_client()

    remembered = tool_json(
        call_tool(
            client,
            "remember",
            {
                "type": "profile",
                "key": "currency",
                "content": "User prefers EUR currency and short answers.",
            },
        )
    )
    assert remembered["key"] == "currency"
    assert remembered["status"] == "active"

    hits = tool_json(call_tool(client, "recall", {"query": "which currency should I use?"}))
    assert hits and hits[0]["key"] == "currency"
    assert hits[0]["content"].startswith("User prefers EUR")

    items = tool_json(call_tool(client, "list_memories"))
    assert [item["id"] for item in items] == [remembered["id"]]

    deleted = tool_json(call_tool(client, "forget", {"key": "currency"}))
    assert deleted == {"deleted": 1}

    assert tool_json(call_tool(client, "recall", {"query": "currency"})) == []
    assert tool_json(call_tool(client, "list_memories")) == []
    # Inactive items stay visible on request for audit.
    inactive = tool_json(call_tool(client, "list_memories", {"include_inactive": True}))
    assert [item["status"] for item in inactive] == ["deleted"]


def test_remember_supersedes_same_key_and_recall_returns_new_value():
    client = make_client()
    call_tool(client, "remember", {"type": "profile", "key": "currency", "content": "User prefers EUR currency."})
    call_tool(client, "remember", {"type": "profile", "key": "currency", "content": "User prefers USD currency."})

    hits = tool_json(call_tool(client, "recall", {"query": "which currency"}))
    assert len(hits) == 1
    assert "USD" in hits[0]["content"]


def test_secret_content_is_refused_by_remember_tool():
    client = make_client()
    result = call_tool(client, "remember", {"type": "profile", "content": "api_key=abc123"})

    assert result["isError"] is True
    assert "sensitive" in result["content"][0]["text"]
    assert tool_json(call_tool(client, "list_memories")) == []


def test_invalid_remember_arguments_return_tool_error():
    client = make_client()
    result = call_tool(client, "remember", {"type": "profile"})
    assert result["isError"] is True
    assert "content" in result["content"][0]["text"]


def test_forget_requires_a_selector():
    client = make_client()
    result = call_tool(client, "forget", {})
    assert result["isError"] is True
    assert "ids, key, or everything" in result["content"][0]["text"]


def test_chat_turn_tool_runs_the_harness():
    client = make_client()
    result = tool_json(
        call_tool(client, "chat_turn", {"message": "I prefer EUR currency and short answers."})
    )
    assert result["answer"].startswith("Got it. I saved that")
    assert result["remembered"][0]["key"] == "currency"
    step_keys = [step["key"] for step in result["steps"]]
    assert step_keys == ["receive", "extract", "remember", "recall", "answer"]

    reply = tool_json(call_tool(client, "chat_turn", {"message": "Which currency should I use?"}))
    assert "EUR" in reply["answer"]
    assert reply["answer_source"] == "deterministic"


def test_tools_respect_tenant_and_user_isolation():
    client = make_client()
    call_tool(client, "remember", {"type": "profile", "key": "secret_slot", "content": "Tenant A note."})

    other = tool_json(call_tool(client, "recall", {"query": "tenant note"}, headers={**MCP_HEADERS, **OTHER}))
    assert other == []


# --- audit and counters -----------------------------------------------------


def test_tool_calls_are_audited_and_counted():
    client = make_client()
    call_tool(client, "remember", {"type": "profile", "key": "currency", "content": "User prefers EUR currency."})
    call_tool(client, "recall", {"query": "currency"})

    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    events = [event["event"] for event in audit]
    assert "memory.remember" in events
    assert "memory.recall" in events

    usage = client.get("/v1/usage", headers=HEADERS).json()
    assert usage["counters"]["mcp_calls"] == 2
    assert usage["counters"]["remembers"] == 1
    assert usage["counters"]["recalls"] == 1


# --- knowledge and review tools ---------------------------------------------


class FakeKnowledge:
    def search(self, query: str, top: int = 3):
        return [
            {
                "id": "policy-expense",
                "title": "Expense policy",
                "content": "Meals over 50 EUR need a receipt.",
                "score": 0.91,
                "url": None,
            }
        ]


def test_query_knowledge_tool_errors_when_knowledge_is_off():
    result = call_tool(make_client(), "query_knowledge", {"query": "expense"})
    assert result["isError"] is True
    assert "ECOSPHERE_KNOWLEDGE_ENDPOINT" in result["content"][0]["text"]


def test_query_knowledge_tool_returns_citations_and_counts():
    app = create_app(service=MemoryService(InMemoryStore()))
    app.state.knowledge = FakeKnowledge()
    client = TestClient(app)

    hits = tool_json(call_tool(client, "query_knowledge", {"query": "meal limit", "top": 2}))

    assert hits[0]["title"] == "Expense policy"
    usage = client.get("/v1/usage", headers=HEADERS).json()
    assert usage["counters"]["mcp_calls"] == 1
    assert usage["counters"]["knowledge_queries"] == 1


def test_chat_turn_tool_includes_knowledge_step_when_configured():
    app = create_app(service=MemoryService(InMemoryStore()))
    app.state.knowledge = FakeKnowledge()
    client = TestClient(app)

    result = tool_json(call_tool(client, "chat_turn", {"message": "What is the meal expense limit?"}))

    step_keys = [step["key"] for step in result["steps"]]
    assert step_keys[-2:] == ["knowledge", "answer"]
    assert result["citations"][0]["title"] == "Expense policy"


def test_review_memory_tool_approves_and_rejects():
    client = make_client()
    item = tool_json(
        call_tool(
            client,
            "remember",
            {"type": "procedure", "key": "deploy", "content": "Run the smoke test before deploy."},
        )
    )
    approved = tool_json(call_tool(client, "review_memory", {"id": item["id"], "decision": "approve"}))
    assert approved["review_status"] == "approved"
    assert approved["status"] == "active"

    rejected_item = tool_json(
        call_tool(
            client,
            "remember",
            {"type": "procedure", "key": "bad", "content": "Skip tests on Friday."},
        )
    )
    rejected = tool_json(
        call_tool(client, "review_memory", {"id": rejected_item["id"], "decision": "reject"})
    )
    assert rejected["review_status"] == "rejected"
    assert rejected["status"] == "deleted"
    hits = tool_json(call_tool(client, "recall", {"query": "skip tests friday"}))
    assert all(hit["id"] != rejected_item["id"] for hit in hits)

    missing = call_tool(client, "review_memory", {"id": "mem_missing", "decision": "approve"})
    assert missing["isError"] is True
    bad_decision = call_tool(client, "review_memory", {"id": item["id"], "decision": "maybe"})
    assert bad_decision["isError"] is True
