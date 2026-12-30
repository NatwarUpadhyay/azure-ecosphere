"""Tests for v2.0.0 interoperability and operations features.

Covers idempotency keys, signed webhooks, local per-agent identity tokens,
the A2A-shaped endpoint and card, SSE run streaming, and OTLP GenAI export.
All tests run locally. No real Entra tenant, A2A client, webhook receiver,
OpenTelemetry collector, or Azure resource is called.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.a2a import agent_card, artifact_event, context_id_for, status_event, working_task
from app.agent_identity import AgentIdentityError, AgentIdentityService, agent_id, blueprint_id
from app.config import Settings
from app.main import create_app
from app.otel import build_otlp_payload, export_otlp, span_count, spans_from_run
from app.service import MemoryService
from app.store import InMemoryStore
from app.webhooks import WebhookError, WebhookRegistry, sign_payload, validate_url, verify_signature

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}
OTHER = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_999"}
OTHER_TENANT = {"X-Ecosphere-Tenant": "fabrikam", "X-Ecosphere-User": "u_482"}


def make_client(settings: Settings | None = None) -> TestClient:
    service = MemoryService(InMemoryStore())
    return TestClient(create_app(service=service, settings=settings or Settings()))


def parse_sse(text: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    for block in text.strip().split("\n\n"):
        name = ""
        data = None
        for line in block.splitlines():
            if line.startswith("event: "):
                name = line[len("event: ") :]
            elif line.startswith("data: "):
                data = json.loads(line[len("data: ") :])
        if data is not None:
            events.append((name, data))
    return events


def parse_a2a_sse(text: str) -> list[dict]:
    rows = []
    for line in text.splitlines():
        if line.startswith("data: "):
            rows.append(json.loads(line[len("data: ") :]))
    return rows


# -- Idempotency ----------------------------------------------------------------


def test_idempotency_key_replays_same_response_and_blocks_different_body():
    client = make_client()
    headers = {**HEADERS, "Idempotency-Key": "run-key-1"}
    body = {"message": "I prefer EUR currency."}
    first = client.post("/v1/agents/run", headers=headers, json=body)
    second = client.post("/v1/agents/run", headers=headers, json=body)
    assert first.status_code == 200, first.text
    assert second.status_code == 200
    assert second.json()["run_id"] == first.json()["run_id"]
    assert second.headers.get("Idempotent-Replayed") == "true"
    assert "Idempotent-Replayed" not in first.headers

    conflict = client.post("/v1/agents/run", headers=headers, json={"message": "Different message."})
    assert conflict.status_code == 409
    assert "different request body" in conflict.json()["detail"]

    # Same key under another user is a separate scope.
    other = client.post("/v1/agents/run", headers={**OTHER, "Idempotency-Key": "run-key-1"}, json=body)
    assert other.status_code == 200
    assert other.json()["run_id"] != first.json()["run_id"]

    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    assert sum(1 for row in audit if row["event"] == "agents.run") == 1
    usage = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert usage["agent_runs"] == 1
    assert usage["idempotent_replays"] == 1


def test_idempotency_validates_key_and_does_not_cache_errors():
    client = make_client()
    bad = client.post("/v1/agents/run", headers={**HEADERS, "Idempotency-Key": "bad key!"}, json={"message": "Hi"})
    assert bad.status_code == 400
    too_long = client.post("/v1/agents/run", headers={**HEADERS, "Idempotency-Key": "k" * 81}, json={"message": "Hi"})
    assert too_long.status_code == 400
    empty_key = client.post("/v1/agents/run", headers={**HEADERS, "Idempotency-Key": "  "}, json={"message": "Hi"})
    assert empty_key.status_code == 400

    headers = {**HEADERS, "Idempotency-Key": "remember-key"}
    failed = client.post("/v1/memory/remember", headers=headers, json={"type": "profile", "content": ""})
    assert failed.status_code == 422
    retry = client.post("/v1/memory/remember", headers=headers, json={"type": "profile", "content": "User prefers EUR."})
    assert retry.status_code == 201
    assert "Idempotent-Replayed" not in retry.headers

    # A request with no key is unchanged.
    one = client.post("/v1/memory/turn", headers=HEADERS, json={"message": "I prefer EUR currency."})
    two = client.post("/v1/memory/turn", headers=HEADERS, json={"message": "I prefer EUR currency."})
    assert one.status_code == 200 and two.status_code == 200

    # Mutating routes that need no body still replay when a key is given.
    first = client.post("/v1/memory/consolidate", headers={**HEADERS, "Idempotency-Key": "consolidate-1"})
    second = client.post("/v1/memory/consolidate", headers={**HEADERS, "Idempotency-Key": "consolidate-1"})
    assert first.status_code == 200
    assert second.headers.get("Idempotent-Replayed") == "true"


# -- Webhooks -------------------------------------------------------------------


def test_webhook_registry_signs_delivers_filters_and_validates():
    sent: list[dict] = []

    def fake_deliver(url, body, headers, timeout):
        sent.append({"url": url, "body": body, "headers": headers, "timeout": timeout})
        return {"ok": True, "status": 204}

    now = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)
    registry = WebhookRegistry(deliver_fn=fake_deliver, clock=lambda: now, timeout=2.0)
    created = registry.register(
        tenant_id="contoso",
        user_id="u_482",
        url="https://receiver.example/hook",
        events=["agents.run", "agents.run", "webhook.test"],
    )
    assert created["secret"].startswith("whsec_")
    assert created["events"] == ["agents.run", "webhook.test"]
    assert "Show once" in created["secret_note"]
    listed = registry.list(tenant_id="contoso", user_id="u_482")
    assert listed and "secret" not in listed[0]
    assert registry.list(tenant_id="contoso", user_id="u_999") == []

    deliveries = registry.dispatch(
        tenant_id="contoso", user_id="u_482", event="agents.run", data={"run_id": "run_1"}
    )
    assert len(deliveries) == 1 and deliveries[0]["ok"] is True
    assert len(sent) == 1
    body = sent[0]["body"]
    headers = sent[0]["headers"]
    assert json.loads(body)["event"] == "agents.run"
    assert headers["X-Ecosphere-Event"] == "agents.run"
    assert verify_signature(created["secret"], headers["X-Ecosphere-Signature"], body, now=now.timestamp())
    assert not verify_signature("wrong", headers["X-Ecosphere-Signature"], body, now=now.timestamp())
    assert not verify_signature(created["secret"], headers["X-Ecosphere-Signature"], body, now=now.timestamp() + 1000)
    assert not verify_signature(created["secret"], "nope", body, now=now.timestamp())
    assert not verify_signature(created["secret"], "t=abc,v1=xx", body, now=now.timestamp())
    assert sign_payload("s", "1", b"x") == sign_payload("s", "1", b"x")
    assert registry.dispatch(tenant_id="contoso", user_id="u_482", event="unknown", data={}) == []
    assert registry.dispatch(tenant_id="contoso", user_id="u_482", event="cloud.plan.created", data={}) == []
    assert registry.list(tenant_id="contoso", user_id="u_482")[0]["last_delivery"]["status"] == 204

    row = registry.get(tenant_id="contoso", user_id="u_482", webhook_id=created["id"])
    assert row is not None and row["secret"] == created["secret"]
    assert registry.get(tenant_id="contoso", user_id="u_999", webhook_id=created["id"]) is None
    assert registry.delete(tenant_id="contoso", user_id="u_999", webhook_id=created["id"]) is False
    assert registry.delete(tenant_id="contoso", user_id="u_482", webhook_id=created["id"]) is True
    assert registry.delete(tenant_id="contoso", user_id="u_482", webhook_id=created["id"]) is False


def test_webhook_registry_failure_limits_and_url_validation():
    def broken(url, body, headers, timeout):
        raise OSError("connection refused")

    registry = WebhookRegistry(deliver_fn=broken)
    created = registry.register(
        tenant_id="t", user_id="u", url="http://127.0.0.1:9999/hook", events=["webhook.test"]
    )
    result = registry.dispatch(tenant_id="t", user_id="u", event="webhook.test", data={})[0]
    assert result["ok"] is False
    assert "connection refused" in result["error"]
    assert registry.list(tenant_id="t", user_id="u")[0]["last_delivery"]["ok"] is False

    assert validate_url("https://example.com/hook") == "https://example.com/hook"
    assert validate_url("http://localhost:8000/hook") == "http://localhost:8000/hook"
    for bad in ("ftp://example.com", "/relative", "http://remote.example/hook", "https://user:pw@example.com/hook", "https://" + "a" * 2050):
        with pytest.raises(WebhookError):
            validate_url(bad)

    for url, events, message in (
        ("https://example.com/h", [], "at least one event"),
        ("https://example.com/h", ["not.real"], "Unknown event"),
    ):
        with pytest.raises(WebhookError, match=message):
            registry.register(tenant_id="t", user_id="u", url=url, events=events)

    for index in range(2):
        registry.register(tenant_id="t", user_id="u", url=f"https://example.com/h{index}", events=["webhook.test"])
    # The failed first registration plus two more hits the cap of three.
    with pytest.raises(WebhookError, match="At most 3"):
        registry.register(tenant_id="t", user_id="u", url="https://example.com/h3", events=["webhook.test"])


def test_webhook_routes_test_delivery_auto_dispatch_and_isolation():
    client = make_client()
    captured: list[dict] = []

    def fake_deliver(url, body, headers, timeout):
        captured.append({"url": url, "body": json.loads(body), "headers": headers})
        return {"ok": True, "status": 202}

    client.app.state.webhooks._deliver = fake_deliver
    created = client.post(
        "/v1/webhooks",
        headers=HEADERS,
        json={"url": "https://receiver.example/hook", "events": ["agents.run", "arch.swarm.run", "webhook.test"]},
    )
    assert created.status_code == 201, created.text
    webhook = created.json()
    assert webhook["secret"].startswith("whsec_")
    webhook_id = webhook["id"]

    listed = client.get("/v1/webhooks", headers=HEADERS).json()
    assert listed["webhooks"][0]["id"] == webhook_id
    assert "secret" not in listed["webhooks"][0]
    assert "webhook.test" in listed["events"]
    assert "not verified" in listed["caveat"].lower() or "no retry" in listed["caveat"].lower()
    assert client.get("/v1/webhooks", headers=OTHER).json()["webhooks"] == []

    tested = client.post(f"/v1/webhooks/{webhook_id}/test", headers=HEADERS)
    assert tested.status_code == 200
    assert tested.json()["ok"] is True
    assert captured[-1]["body"]["event"] == "webhook.test"
    assert verify_signature(
        webhook["secret"], captured[-1]["headers"]["X-Ecosphere-Signature"], json.dumps(captured[-1]["body"], separators=(",", ":")).encode()
    )

    run = client.post("/v1/agents/run", headers=HEADERS, json={"message": "I prefer EUR currency."})
    assert run.status_code == 200
    assert captured[-1]["body"]["event"] == "agents.run"
    assert captured[-1]["body"]["data"]["run_id"] == run.json()["run_id"]

    review = client.post("/v1/arch/review", headers=HEADERS, json={})
    assert review.status_code == 200
    assert captured[-1]["body"]["event"] == "arch.swarm.run"

    # A second user cannot test or delete this webhook.
    assert client.post(f"/v1/webhooks/{webhook_id}/test", headers=OTHER).status_code == 404
    assert client.delete(f"/v1/webhooks/{webhook_id}", headers=OTHER).status_code == 404
    assert client.delete(f"/v1/webhooks/{webhook_id}", headers=HEADERS).json()["deleted"] is True
    assert client.delete(f"/v1/webhooks/{webhook_id}", headers=HEADERS).status_code == 404
    assert client.post(f"/v1/webhooks/{webhook_id}/test", headers=HEADERS).status_code == 404

    bad = client.post("/v1/webhooks", headers=HEADERS, json={"url": "http://remote.example/h", "events": ["agents.run"]})
    assert bad.status_code == 400
    usage = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert usage["webhook_deliveries"] >= 3

    # A failing receiver is reported as a delivery failure, not an API error.
    client.app.state.webhooks._deliver = lambda url, body, headers, timeout: (_ for _ in ()).throw(OSError("down"))
    second = client.post(
        "/v1/webhooks", headers=HEADERS, json={"url": "https://receiver.example/down", "events": ["webhook.test"]}
    ).json()
    failed = client.post(f"/v1/webhooks/{second['id']}/test", headers=HEADERS)
    assert failed.status_code == 200
    assert failed.json()["ok"] is False
    assert "down" in failed.json()["error"]
    assert client.get("/v1/usage", headers=HEADERS).json()["counters"]["webhook_failures"] == 1


# -- Agent identity -------------------------------------------------------------


def test_agent_identity_manifest_tokens_and_verify_routes():
    client = make_client()
    manifest = client.get("/v1/agents/identities", headers=HEADERS)
    assert manifest.status_code == 200
    data = manifest.json()
    assert data["mode"] == "local-signed"
    assert data["blueprint_id"] == blueprint_id("contoso")
    assert len(data["agents"]) == 6
    assert {row["agent"] for row in data["agents"]} == {"policy", "router", "memory", "context", "planner", "synthesizer"}
    policy = next(row for row in data["agents"] if row["agent"] == "policy")
    assert policy["agent_id"] == agent_id("contoso", "policy")
    assert policy["credential_scope"] == "policy:guardrail"
    assert policy["tools"] == ["secret_guard"]
    assert data["entra"]["live_verified"] is False
    assert "not verified" in data["caveat"].lower()
    # Another tenant gets a different blueprint and agent ids.
    assert blueprint_id("fabrikam") != blueprint_id("contoso")
    assert agent_id("fabrikam", "policy") != agent_id("contoso", "policy")

    issued = client.post("/v1/agents/identity/token", headers=HEADERS, json={"agent": "memory", "ttl_seconds": 120})
    assert issued.status_code == 200, issued.text
    token_data = issued.json()
    assert token_data["token_type"] == "Bearer"
    assert token_data["expires_in"] == 120
    assert token_data["claims"]["agent"] == "memory"
    assert token_data["claims"]["scope"] == "memory:read-write"
    assert token_data["claims"]["tenant_id"] == "contoso"
    assert "not verified" in token_data["caveat"].lower()

    verified = client.post("/v1/agents/identity/verify", headers=HEADERS, json={"token": token_data["token"]})
    assert verified.status_code == 200
    assert verified.json()["valid"] is True
    assert verified.json()["claims"]["agent"] == "memory"

    wrong_user = client.post("/v1/agents/identity/verify", headers=OTHER, json={"token": token_data["token"]}).json()
    assert wrong_user["valid"] is False and wrong_user["reason"] == "user mismatch"
    wrong_tenant = client.post("/v1/agents/identity/verify", headers=OTHER_TENANT, json={"token": token_data["token"]}).json()
    assert wrong_tenant["valid"] is False and wrong_tenant["reason"] == "tenant mismatch"

    tampered = token_data["token"][:-2] + ("aa" if not token_data["token"].endswith("aa") else "bb")
    assert client.post("/v1/agents/identity/verify", headers=HEADERS, json={"token": tampered}).json()["valid"] is False
    assert client.post("/v1/agents/identity/verify", headers=HEADERS, json={"token": "not-a-token"}).json()["reason"] == "malformed token"
    assert client.post("/v1/agents/identity/token", headers=HEADERS, json={"agent": "nobody"}).status_code == 404
    assert client.post("/v1/agents/identity/token", headers=HEADERS, json={"agent": "policy", "ttl_seconds": 0}).status_code == 422
    assert client.post("/v1/agents/identity/token", headers=HEADERS, json={"agent": "policy", "ttl_seconds": 3601}).status_code == 422
    usage = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert usage["agent_tokens_issued"] == 1


def test_agent_identity_service_expiry_entra_mode_and_bad_tokens():
    clock_value = [1_000_000.0]
    service = AgentIdentityService(
        "unit-secret", clock=lambda: clock_value[0], entra_tenant_id="tenant-guid", blueprint_app_id="app-guid", default_ttl_seconds=30
    )
    assert service.mode == "entra-blueprint-configured"
    manifest = service.identities("contoso")
    assert manifest["entra"]["tenant_id"] == "tenant-guid"
    assert manifest["entra"]["blueprint_app_id"] == "app-guid"
    assert manifest["entra"]["live_verified"] is False

    issued = service.issue(tenant_id="contoso", user_id="u_1", agent="policy")
    assert issued["expires_in"] == 30
    assert service.verify(issued["token"], tenant_id="contoso", user_id="u_1")["valid"] is True
    clock_value[0] += 31
    expired = service.verify(issued["token"])
    assert expired["valid"] is False and expired["reason"] == "token expired"

    with pytest.raises(AgentIdentityError, match="Unknown team agent"):
        service.issue(tenant_id="contoso", user_id="u_1", agent="memory.helper")
    with pytest.raises(AgentIdentityError, match="between 1 and 3600"):
        service.issue(tenant_id="contoso", user_id="u_1", agent="policy", ttl_seconds=0)

    assert service.verify("x")["reason"] == "malformed token"
    assert service.verify("a.b.c")["reason"] == "bad signature"
    # Valid signature over a payload with the wrong algorithm is rejected.
    import base64
    import hashlib
    import hmac

    def b64(raw: bytes) -> str:
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    header = b64(json.dumps({"alg": "none", "typ": "JWT"}).encode())
    payload = b64(json.dumps({"iss": "ecosphere-local", "aud": "ecosphere-api", "exp": 9_999_999_999}).encode())
    signing_input = f"{header}.{payload}"
    sig = b64(hmac.new(b"unit-secret", signing_input.encode(), hashlib.sha256).digest())
    assert service.verify(f"{signing_input}.{sig}")["reason"] == "unsupported algorithm"
    garbage_input = "@@@.@@@"
    garbage_sig = b64(hmac.new(b"unit-secret", garbage_input.encode(), hashlib.sha256).digest())
    assert service.verify(f"{garbage_input}.{garbage_sig}")["reason"] == "malformed token"
    assert service.verify("@@@.@@@.@@@")["reason"] == "bad signature"


# -- A2A ------------------------------------------------------------------------


def _a2a_payload(method: str, params: dict | None = None, request_id: int = 1) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}}


def _message_params(text: str) -> dict:
    return {"message": {"kind": "message", "role": "user", "messageId": "msg_1", "parts": [{"kind": "text", "text": text}]}}


def test_a2a_agent_card_send_tasks_get_and_errors():
    client = make_client()
    card = client.get("/.well-known/agent-card.json")
    assert card.status_code == 200
    data = card.json()
    assert data["url"] == "http://127.0.0.1:8000/a2a"
    assert data["capabilities"]["streaming"] is True
    assert data["capabilities"]["pushNotifications"] is False
    assert len(data["skills"]) == 3
    assert data["securitySchemes"]["ecosphereTenant"]["name"] == "X-Ecosphere-Tenant"
    assert "not verified" in data["x-ecosphere"]["caveat"].lower()
    assert agent_card(base_url="https://eco.example/", version="2.0.0")["url"] == "https://eco.example/a2a"

    sent = client.post("/a2a", headers=HEADERS, json=_a2a_payload("message/send", _message_params("I prefer EUR currency.")))
    assert sent.status_code == 200, sent.text
    rpc = sent.json()
    assert rpc["jsonrpc"] == "2.0" and rpc["id"] == 1
    task = rpc["result"]
    assert task["kind"] == "task"
    assert task["status"]["state"] == "completed"
    assert task["id"].startswith("run_")
    assert task["contextId"].startswith("ctx_")
    assert "saved" in task["status"]["message"]["parts"][0]["text"].lower()
    assert task["artifacts"][0]["parts"][0]["text"] == task["status"]["message"]["parts"][0]["text"]
    assert task["metadata"]["route"] == "memory"

    fetched = client.post("/a2a", headers=HEADERS, json=_a2a_payload("tasks/get", {"id": task["id"]}, 2))
    assert fetched.status_code == 200
    restored = fetched.json()["result"]
    assert restored["id"] == task["id"]
    assert restored["status"]["state"] == "completed"
    assert restored["contextId"] == task["contextId"]
    assert client.post("/a2a", headers=OTHER, json=_a2a_payload("tasks/get", {"id": task["id"]}, 3)).json()["error"]["code"] == -32001

    # An in-progress checkpoint is reported as a working task.
    client.app.state.checkpoints.save(
        {
            "run_id": "run_abc12345",
            "tenant_id": "contoso",
            "user_id": "u_482",
            "message": "Still working",
            "status": "running",
            "saved_at": "2026-12-30T00:00:00+00:00",
        }
    )
    working = client.post("/a2a", headers=HEADERS, json=_a2a_payload("tasks/get", {"id": "run_abc12345"})).json()["result"]
    assert working["status"]["state"] == "working"

    assert client.post("/a2a", headers=HEADERS, json=_a2a_payload("message/send", {"message": {"parts": []}})).json()["error"]["code"] == -32602
    assert client.post("/a2a", headers=HEADERS, json=_a2a_payload("message/send", {})).json()["error"]["code"] == -32602
    assert client.post("/a2a", headers=HEADERS, json=_a2a_payload("message/stream", {})).json()["error"]["code"] == -32602
    assert client.post("/a2a", headers=HEADERS, json=_a2a_payload("tasks/get", {})).json()["error"]["code"] == -32602
    assert client.post("/a2a", headers=HEADERS, json=_a2a_payload("unknown/method")).json()["error"]["code"] == -32601
    assert client.post("/a2a", headers=HEADERS, json={"id": 5, "method": "x"}).status_code == 400
    assert client.post("/a2a", headers=HEADERS, content="{bad json",).status_code == 400
    bad_utf8 = client.post("/a2a", headers=HEADERS, content="not json", )
    assert bad_utf8.json()["error"]["code"] == -32700
    usage = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert usage["a2a_messages"] >= 8


def test_a2a_message_stream_emits_status_updates_artifact_and_final():
    client = make_client()
    response = client.post("/a2a", headers=HEADERS, json=_a2a_payload("message/stream", _message_params("I prefer EUR currency."), 7))
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_a2a_sse(response.text)
    assert events, response.text
    assert all(event["jsonrpc"] == "2.0" and event["id"] == 7 for event in events)
    results = [event["result"] for event in events]
    assert results[0]["kind"] == "status-update" and results[0]["status"]["state"] == "working"
    assert any(row["kind"] == "status-update" and "Router agent" in row["status"]["message"]["parts"][0]["text"] for row in results)
    artifact = next(row for row in results if row["kind"] == "artifact-update")
    assert artifact["lastChunk"] is True
    final = results[-1]
    assert final["kind"] == "status-update" and final["final"] is True and final["status"]["state"] == "completed"
    assert final["status"]["message"]["parts"][0]["text"].strip()
    assert all(row.get("taskId") for row in results)
    # Small helper functions are covered directly too.
    assert working_task("t", context_id="c", detail="d")["status"]["state"] == "working"
    assert status_event("t", context_id="c", state="working", text="x", final=False)["final"] is False
    assert artifact_event("t", context_id="c", answer="a")["artifact"]["parts"][0]["text"] == "a"
    assert context_id_for(tenant_id="t", user_id="u", message="m") == context_id_for(tenant_id="t", user_id="u", message="m")


# -- SSE run trace --------------------------------------------------------------


def test_sse_run_stream_emits_started_steps_and_completed():
    client = make_client()
    response = client.post(
        "/v1/agents/run/stream",
        headers=HEADERS,
        json={"message": "We need a chat assistant for 800 users in the EU with private networking", "helper_depth": 0},
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(response.text)
    names = [name for name, _ in events]
    assert names[0] == "run.started"
    assert names[-1] == "run.completed"
    assert names.count("agent.step") >= 6
    started = events[0][1]
    assert started["run_id"].startswith("run_") and started["max_hops"] == 5
    steps = [data for name, data in events if name == "agent.step"]
    assert all(data["run_id"] == started["run_id"] for data in steps)
    assert {data["agent"] for data in steps} >= {"policy", "router", "memory", "context", "planner", "synthesizer"}
    completed = events[-1][1]["result"]
    assert completed["run_id"] == started["run_id"]
    assert completed["route"] == "plan"
    assert completed["plan"]["status"] == "proposed"

    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    assert sum(1 for row in audit if row["event"] == "agents.run") == 1
    traces = client.get("/v1/observability/genai", headers=HEADERS).json()
    assert traces["trace_count"] == 1 and traces["span_count"] >= 2


def test_sse_run_stream_reports_errors_as_events():
    client = make_client()
    response = client.post(
        "/v1/agents/run/stream", headers=HEADERS, json={"message": "Hello", "helper_depth": 2}
    )
    assert response.status_code == 200
    events = parse_sse(response.text)
    names = [name for name, _ in events]
    assert names == ["run.started", "run.error"]
    assert "exceeds the limit" in events[-1][1]["detail"]


# -- OpenTelemetry GenAI export -------------------------------------------------


def test_otel_trace_view_and_local_export_without_endpoint():
    client = make_client()
    empty = client.get("/v1/observability/genai", headers=HEADERS).json()
    assert empty["mode"] == "local"
    assert empty["endpoint_configured"] is False
    assert empty["trace_count"] == 0 and empty["span_count"] == 0
    assert empty["otlp"]["resourceSpans"][0]["scopeSpans"][0]["spans"] == []
    none = client.post("/v1/observability/export", headers=HEADERS).json()
    assert none["exported"] is False and "No agent traces" in none["reason"]

    client.post("/v1/agents/run", headers=HEADERS, json={"message": "I prefer EUR currency."})
    view = client.get("/v1/observability/genai", headers=HEADERS).json()
    assert view["trace_count"] == 1
    assert view["span_count"] >= 2
    assert view["traces"][0]["route"] == "memory"
    assert len(view["traces"][0]["trace_id"]) == 32
    span_list = view["otlp"]["resourceSpans"][0]["scopeSpans"][0]["spans"]
    root = span_list[0]
    assert root["name"].startswith("invoke_agent ecosphere.team")
    assert "parentSpanId" not in root
    assert len(root["traceId"]) == 32 and len(root["spanId"]) == 16
    attrs = {row["key"]: row["value"] for row in root["attributes"]}
    assert attrs["gen_ai.operation.name"]["stringValue"] == "invoke_agent"
    assert attrs["gen_ai.system"]["stringValue"] == "ecosphere"
    assert attrs["ecosphere.run_id"]["stringValue"]
    assert all(child["parentSpanId"] == root["spanId"] for child in span_list[1:])
    child_attrs = {row["key"]: row["value"] for row in span_list[1]["attributes"]}
    assert child_attrs["ecosphere.step.status"]["stringValue"] == "ok"
    resource = {row["key"]: row["value"] for row in view["otlp"]["resourceSpans"][0]["resource"]["attributes"]}
    assert resource["service.name"]["stringValue"] == "ecosphere"
    assert "not verified" in view["caveat"].lower()

    local = client.post("/v1/observability/export", headers=HEADERS).json()
    assert local["exported"] is False
    assert "ECOSPHERE_OTEL_ENDPOINT is not set" in local["reason"]
    assert local["spans"] == view["span_count"]
    assert "resourceSpans" in local["otlp"]
    # Another user sees no traces from this user.
    assert client.get("/v1/observability/genai", headers=OTHER).json()["trace_count"] == 0


def test_otel_export_to_configured_endpoint_success_and_failure(monkeypatch):
    settings = Settings(otel_endpoint="http://collector.example:4318", otel_service_name="ecosphere-test")
    client = make_client(settings)
    client.post("/v1/agents/run", headers=HEADERS, json={"message": "I prefer EUR currency."})
    view = client.get("/v1/observability/genai", headers=HEADERS).json()
    assert view["mode"] == "otlp-http" and view["endpoint_configured"] is True
    assert view["service_name"] == "ecosphere-test"

    calls: list[dict] = []

    def fake_export(payload, endpoint):
        calls.append({"payload": payload, "endpoint": endpoint})
        return {"ok": True, "status": 200, "url": endpoint + "/v1/traces"}

    monkeypatch.setattr(main_module, "export_otlp", fake_export)
    ok = client.post("/v1/observability/export", headers=HEADERS).json()
    assert ok["exported"] is True
    assert ok["spans"] >= 2
    assert calls and calls[0]["endpoint"] == "http://collector.example:4318"
    assert "resourceSpans" in calls[0]["payload"]
    assert client.get("/v1/usage", headers=HEADERS).json()["counters"]["otel_exports"] == 1

    def fail_export(payload, endpoint):
        raise OSError("collector down")

    monkeypatch.setattr(main_module, "export_otlp", fail_export)
    failed = client.post("/v1/observability/export", headers=HEADERS).json()
    assert failed["exported"] is False
    assert "collector down" in failed["reason"]
    assert client.get("/v1/usage", headers=HEADERS).json()["counters"]["otel_export_failures"] == 1


def test_otel_payload_shapes_and_transport(monkeypatch):
    synthetic = {
        "run_id": "run_synthetic1",
        "route": "memory",
        "answer_source": "deterministic",
        "answer_model": None,
        "duration_ms": 25,
        "hops": 2,
        "audit_chain_valid": True,
        "agents": [
            {"agent": "policy", "name": "Policy agent", "status": "blocked", "detail": "blocked", "handoff_to": "router", "ms": 5},
            {"agent": "synthesizer", "name": "Synthesizer agent", "status": "ok", "detail": "done", "handoff_to": None, "ms": 25},
        ],
    }
    spans = spans_from_run(synthetic)
    assert len(spans) == 3
    assert spans[0]["status"]["code"] == 2
    assert spans[1]["status"]["code"] == 2
    assert spans[2]["status"]["code"] == 1
    root_attrs = {row["key"]: row["value"] for row in spans[0]["attributes"]}
    assert root_attrs["gen_ai.response.finish_reasons"]["arrayValue"]["values"][0]["stringValue"] == "deterministic"
    payload = build_otlp_payload([synthetic, synthetic], service_name="svc", version="2.0.0")
    assert span_count(payload) == 6

    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, n=-1):
            return b""

    captured: list[urllib.request.Request] = []

    def fake_urlopen(request, timeout):
        captured.append(request)
        return FakeResponse()

    monkeypatch.setattr("app.otel.urllib.request.urlopen", fake_urlopen)
    outcome = export_otlp(payload, "http://collector.example:4318/", timeout=1.5)
    assert outcome == {"ok": True, "status": 200, "url": "http://collector.example:4318/v1/traces"}
    assert captured[0].full_url == "http://collector.example:4318/v1/traces"
    assert captured[0].method == "POST"
    assert json.loads(captured[0].data)["resourceSpans"]
