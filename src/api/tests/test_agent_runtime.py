"""Runtime hardening tests for the agent team (N6-N10 in docs/architecture-next.md)."""

from __future__ import annotations

import json
import time

import pytest
from fastapi.testclient import TestClient

from app.answer import ModelError
from app.checkpoints import (
    CheckpointNotFound,
    FileCheckpointStore,
    InMemoryCheckpointStore,
    build_checkpoint_store,
)
from app.main import create_app
from app.orchestrator import (
    MAX_SUBAGENT_DEPTH,
    AgentToolbox,
    SubAgentDepthError,
    ToolNotAllowedError,
    check_agent_tool,
    resume_team,
    run_team,
    team_roster,
)
from app.service import MemoryService
from app.store import InMemoryStore

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}
OTHER = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_999"}
PLAN_MESSAGE = "We need a chat assistant for 800 users in the EU with private networking"
MEMORY_MESSAGE = "I prefer EUR currency and short answers."


class FakeModel:
    """Records messages and returns a fixed answer or raises."""

    deployment = "gpt-4o-mini"

    def __init__(self, answer: str = "Model-written answer.", error: Exception | None = None) -> None:
        self.answer = answer
        self.error = error
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        if self.error:
            raise self.error
        return self.answer


def make_service() -> MemoryService:
    return MemoryService(InMemoryStore())


def make_client() -> TestClient:
    return TestClient(create_app(service=make_service()))


def checkpoint(run_id: str, *, tenant: str = "contoso", user: str = "u_482", saved_at: str = "2026-12-29T10:00:00+00:00") -> dict:
    return {
        "checkpoint_version": "1",
        "run_id": run_id,
        "tenant_id": tenant,
        "user_id": user,
        "message": "hello",
        "status": "running",
        "steps": [],
        "handoffs": [],
        "saved_at": saved_at,
    }


def agents_run_events(service: MemoryService, run_id: str) -> list[dict]:
    return [
        event
        for event in service.audit.recent(tenant_id="contoso", user_id="u_482", limit=500)
        if event["event"] == "agents.run" and event.get("run_id") == run_id
    ]


# --- N6: optional model-backed synthesizer ---------------------------------------


def test_synthesizer_uses_model_when_configured_and_marks_answer_source():
    service = make_service()
    model = FakeModel("Model-written answer.")
    body = run_team(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message=PLAN_MESSAGE,
        model=model,
    )

    assert body["answer"] == "Model-written answer."
    assert body["answer_source"] == "model"
    assert body["answer_model"] == "gpt-4o-mini"
    synth = body["agents"][-1]
    assert synth["agent"] == "synthesizer"
    assert synth["status"] == "ok"
    assert "gpt-4o-mini" in synth["detail"]
    assert body["hops"] == 5
    assert len(model.calls) == 1
    prompt = model.calls[0][1]["content"]
    assert PLAN_MESSAGE in prompt
    assert "Status: proposed" in prompt
    assert body["plan"]["plan_hash"] in prompt
    assert "No deployment" in model.calls[0][0]["content"] or "Never deploy" in model.calls[0][0]["content"]
    counters = service.telemetry.snapshot(tenant_id="contoso", user_id="u_482")
    assert counters["agent_model_answers"] == 1
    event = agents_run_events(service, body["run_id"])[0]
    assert event["answer_source"] == "model"


def test_synthesizer_falls_back_to_deterministic_answer_on_model_failure():
    deterministic = run_team(
        make_service(), tenant_id="contoso", user_id="u_482", message=PLAN_MESSAGE
    )
    service = make_service()
    model = FakeModel(error=ModelError("HTTP 503"))
    body = run_team(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message=PLAN_MESSAGE,
        model=model,
    )

    assert body["answer"] == deterministic["answer"]
    assert body["answer_source"] == "model_fallback"
    assert body["answer_model"] is None
    synth = body["agents"][-1]
    assert synth["status"] == "warn"
    assert "Model call failed (ModelError)" in synth["detail"]
    assert "deterministic answer" in synth["detail"]
    assert body["audit_chain_valid"] is True
    counters = service.telemetry.snapshot(tenant_id="contoso", user_id="u_482")
    assert counters["agent_model_fallbacks"] == 1


def test_without_a_model_the_local_output_stays_deterministic():
    service = make_service()
    body = run_team(service, tenant_id="contoso", user_id="u_482", message=PLAN_MESSAGE)
    assert body["answer_source"] == "deterministic"
    assert body["answer_model"] is None
    synth = body["agents"][-1]
    assert synth["status"] == "ok"
    assert synth["detail"].startswith("Joined the planner output")
    assert body["not_verified"].startswith("Local mode")
    assert body["audit_chain_valid"] is True


def test_blocked_route_never_calls_the_model():
    service = make_service()
    model = FakeModel()
    body = run_team(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message="password=hunter2",
        model=model,
    )
    assert body["route"] == "blocked"
    assert body["answer_source"] == "deterministic"
    assert model.calls == []
    assert "did not store" in body["answer"]


def test_http_run_uses_a_configured_model_and_validates_the_helper_depth():
    app = create_app(service=make_service())
    app.state.model = FakeModel("HTTP model answer.")
    client = TestClient(app)

    ok = client.post("/v1/agents/run", headers=HEADERS, json={"message": PLAN_MESSAGE})
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["answer"] == "HTTP model answer."
    assert body["answer_source"] == "model"

    refused = client.post(
        "/v1/agents/run", headers=HEADERS, json={"message": PLAN_MESSAGE, "helper_depth": 2}
    )
    assert refused.status_code == 400
    assert "limit of 1" in refused.json()["detail"]
    assert "cannot spawn another helper" in refused.json()["detail"]


# --- N7: parallel fan-out for context and planner --------------------------------


def test_plan_route_fans_out_context_and_planner_workers_in_parallel(monkeypatch):
    service = make_service()
    real_preview = service.preview_context
    real_plan = service.plan_cloud

    def slow_preview(**kwargs):
        time.sleep(0.2)
        return real_preview(**kwargs)

    def slow_plan(**kwargs):
        time.sleep(0.2)
        return real_plan(**kwargs)

    monkeypatch.setattr(service, "preview_context", slow_preview)
    monkeypatch.setattr(service, "plan_cloud", slow_plan)
    body = run_team(service, tenant_id="contoso", user_id="u_482", message=PLAN_MESSAGE)

    assert body["route"] == "plan"
    assert body["fanout"] == {"mode": "parallel", "workers": ["context", "planner"]}
    # Two 200 ms workers overlap: sequential would take at least 400 ms.
    assert body["duration_ms"] < 360
    assert [step["agent"] for step in body["agents"]] == [
        "policy", "router", "memory", "context", "planner", "synthesizer"
    ]
    assert [h["from"] for h in body["handoffs"]] == ["policy", "router", "memory", "context", "planner"]
    assert body["hops"] == len(body["handoffs"]) == 5
    assert body["audit_chain_valid"] is True
    event = agents_run_events(service, body["run_id"])[0]
    assert event["parallel"] is True


def test_memory_route_runs_workers_sequentially_and_skips_the_planner():
    body = run_team(make_service(), tenant_id="contoso", user_id="u_482", message=MEMORY_MESSAGE)
    assert body["route"] == "memory"
    assert body["fanout"] == {"mode": "sequential", "workers": []}
    statuses = {step["agent"]: step["status"] for step in body["agents"]}
    assert statuses["planner"] == "skip"
    assert body["hops"] == 4


# --- N8: checkpoints and resume ---------------------------------------------------


def test_checkpoints_save_each_hop_and_resume_finishes_the_run(tmp_path):
    service = make_service()
    store = FileCheckpointStore(tmp_path)
    original_plan = service.plan_cloud
    attempts = {"count": 0}

    def crashing_plan(**kwargs):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise RuntimeError("simulated process crash in the planner worker")
        return original_plan(**kwargs)

    service.plan_cloud = crashing_plan  # type: ignore[method-assign]
    with pytest.raises(RuntimeError, match="simulated process crash"):
        run_team(
            service,
            tenant_id="contoso",
            user_id="u_482",
            message=PLAN_MESSAGE,
            checkpoints=store,
        )
    service.plan_cloud = original_plan  # type: ignore[method-assign]

    # The checkpoint on disk is enough for a fresh store instance (a new process).
    restarted = FileCheckpointStore(tmp_path)
    runs = restarted.list(tenant_id="contoso", user_id="u_482")
    assert len(runs) == 1
    saved = runs[0]
    assert saved["status"] == "running"
    assert [step["agent"] for step in saved["steps"]] == ["policy", "router", "memory"]
    assert len(saved["handoffs"]) == 3
    run_id = saved["run_id"]
    assert restarted.load(run_id=run_id, tenant_id="contoso", user_id="u_999") is None

    resumed = resume_team(
        service,
        restarted,
        tenant_id="contoso",
        user_id="u_482",
        run_id=run_id,
    )
    reference = run_team(
        make_service(),
        tenant_id="contoso",
        user_id="u_482",
        message=PLAN_MESSAGE,
    )
    assert resumed["run_id"] == run_id
    assert resumed["resumed"] is True
    assert resumed["hops"] == 5
    assert [step["agent"] for step in resumed["agents"]] == [
        "policy", "router", "memory", "context", "planner", "synthesizer"
    ]
    assert [(h["from"], h["to"], h["summary"]) for h in resumed["handoffs"]] == [
        (h["from"], h["to"], h["summary"]) for h in reference["handoffs"]
    ]
    assert resumed["answer"] == reference["answer"]
    assert resumed["audit_chain_valid"] is True
    assert len(agents_run_events(service, run_id)) == 1

    # Completed checkpoints resume idempotently: same result, no new audit event.
    completed = restarted.load(run_id=run_id, tenant_id="contoso", user_id="u_482")
    assert completed["status"] == "complete"
    again = resume_team(service, restarted, tenant_id="contoso", user_id="u_482", run_id=run_id)
    assert again == resumed
    assert len(agents_run_events(service, run_id)) == 1

    with pytest.raises(CheckpointNotFound):
        resume_team(service, restarted, tenant_id="contoso", user_id="u_999", run_id=run_id)
    with pytest.raises(CheckpointNotFound):
        resume_team(service, restarted, tenant_id="contoso", user_id="u_482", run_id="run_000000000000")


def test_http_runs_list_and_resume_return_the_saved_result():
    client = make_client()
    first = client.post("/v1/agents/run", headers=HEADERS, json={"message": PLAN_MESSAGE})
    assert first.status_code == 200
    body = first.json()
    run_id = body["run_id"]

    listing = client.get("/v1/agents/runs", headers=HEADERS)
    assert listing.status_code == 200
    data = listing.json()
    assert data["checkpoint_store"] == "memory"
    assert len(data["runs"]) == 1
    row = data["runs"][0]
    assert row["run_id"] == run_id
    assert row["status"] == "complete"
    assert row["route"] == "plan"
    assert row["hops"] == 5
    assert row["answer_source"] == "deterministic"
    assert row["agents_saved"] == 6

    resumed = client.post(f"/v1/agents/runs/{run_id}/resume", headers=HEADERS)
    assert resumed.status_code == 200
    assert resumed.json() == body

    other = client.post(f"/v1/agents/runs/{run_id}/resume", headers=OTHER)
    assert other.status_code == 404
    missing = client.post("/v1/agents/runs/run_000000000000/resume", headers=HEADERS)
    assert missing.status_code == 404
    assert client.get("/v1/agents/runs", headers=HEADERS).json()["runs"][0]["run_id"] == run_id


def test_checkpoint_stores_roundtrip_scope_cap_and_bad_files(tmp_path):
    memory = InMemoryCheckpointStore(max_per_user=2)
    memory.save(checkpoint("run_aaaaaaaaaaaa", saved_at="2026-12-29T10:00:00+00:00"))
    memory.save(checkpoint("run_bbbbbbbbbbbb", saved_at="2026-12-29T10:01:00+00:00"))
    memory.save(checkpoint("run_cccccccccccc", saved_at="2026-12-29T10:02:00+00:00"))
    rows = memory.list(tenant_id="contoso", user_id="u_482")
    assert [row["run_id"] for row in rows] == ["run_cccccccccccc", "run_bbbbbbbbbbbb"]
    assert memory.load(run_id="run_aaaaaaaaaaaa", tenant_id="contoso", user_id="u_482") is None
    loaded = memory.load(run_id="run_cccccccccccc", tenant_id="contoso", user_id="u_482")
    loaded["status"] = "changed"
    assert memory.load(run_id="run_cccccccccccc", tenant_id="contoso", user_id="u_482")["status"] == "running"
    assert memory.list(tenant_id="contoso", user_id="u_999") == []
    assert memory.load(run_id="run_cccccccccccc", tenant_id="contoso", user_id="u_999") is None

    files = FileCheckpointStore(tmp_path / "runs")
    files.save(checkpoint("run_aaaaaaaaaaaa", tenant="other", user="u_1"))
    files.save(checkpoint("run_bbbbbbbbbbbb", saved_at="2026-12-29T10:05:00+00:00"))
    (tmp_path / "runs" / "run_deadbeef.json").write_text("{broken json", encoding="utf-8")
    assert [row["run_id"] for row in files.list(tenant_id="contoso", user_id="u_482")] == [
        "run_bbbbbbbbbbbb"
    ]
    assert files.load(run_id="run_aaaaaaaaaaaa", tenant_id="other", user_id="u_1")["run_id"] == "run_aaaaaaaaaaaa"
    assert files.load(run_id="run_aaaaaaaaaaaa", tenant_id="contoso", user_id="u_482") is None
    assert files.load(run_id="../escape", tenant_id="contoso", user_id="u_482") is None
    with pytest.raises(ValueError):
        files.save(checkpoint("../escape"))
    assert isinstance(build_checkpoint_store(""), InMemoryCheckpointStore)
    assert isinstance(build_checkpoint_store(str(tmp_path / "built")), FileCheckpointStore)


# --- N9: sub-agent helper with a depth limit -------------------------------------


def test_helper_runs_at_depth_one_and_keeps_the_hop_budget():
    service = make_service()
    run_team(service, tenant_id="contoso", user_id="u_482", message=MEMORY_MESSAGE)
    body = run_team(
        service,
        tenant_id="contoso",
        user_id="u_482",
        message="Which currency should I use?",
        helper_depth=1,
    )
    assert body["max_depth"] == MAX_SUBAGENT_DEPTH == 1
    assert len(body["subagents"]) == 1
    helper = body["subagents"][0]
    assert helper["agent"] == "memory.helper"
    assert helper["parent"] == "memory"
    assert helper["depth"] == 1
    assert helper["status"] == "ok"
    assert helper["tool"] == "recall_preview"
    assert helper["credential"] == "memory:read-only"
    assert "Read-only recall preview" in helper["detail"]
    assert "Helper:" in body["agents"][2]["detail"]
    assert body["hops"] == 4
    assert body["hops"] <= body["max_hops"] == 5
    counters = service.telemetry.snapshot(tenant_id="contoso", user_id="u_482")
    assert counters["subagent_calls"] == 1


def test_recursive_helper_request_is_refused_with_a_clear_detail():
    service = make_service()
    with pytest.raises(SubAgentDepthError, match="exceeds the limit of 1"):
        run_team(
            service,
            tenant_id="contoso",
            user_id="u_482",
            message=MEMORY_MESSAGE,
            helper_depth=2,
        )
    with pytest.raises(SubAgentDepthError, match="must be 0 or 1"):
        run_team(
            service,
            tenant_id="contoso",
            user_id="u_482",
            message=MEMORY_MESSAGE,
            helper_depth=-1,
        )
    box = AgentToolbox(service, tenant_id="contoso", user_id="u_482")
    with pytest.raises(SubAgentDepthError, match="cannot spawn another helper"):
        box.spawn_helper("memory.helper", parent_depth=1, message=MEMORY_MESSAGE)
    assert service.audit.events == []

    client = make_client()
    refused = client.post(
        "/v1/agents/run", headers=HEADERS, json={"message": MEMORY_MESSAGE, "helper_depth": 2}
    )
    assert refused.status_code == 400
    assert "cannot spawn another helper" in refused.json()["detail"]
    assert client.post(
        "/v1/agents/run", headers=HEADERS, json={"message": MEMORY_MESSAGE, "helper_depth": -1}
    ).status_code == 422


def test_blocked_route_does_not_spawn_a_helper():
    body = run_team(
        make_service(),
        tenant_id="contoso",
        user_id="u_482",
        message="password=hunter2",
        helper_depth=1,
    )
    assert body["subagents"] == []
    assert body["hops"] == 3
    assert body["hops"] <= body["max_hops"] == 5


# --- N10: per-agent tool allow-lists and credential scopes ------------------------


def test_worker_cannot_call_a_tool_outside_its_allow_list():
    service = make_service()
    box = AgentToolbox(service, tenant_id="contoso", user_id="u_482")

    with pytest.raises(ToolNotAllowedError, match="not allowed for agent 'context'") as excinfo:
        box.call("context", "build_plan", message=PLAN_MESSAGE)
    assert "Allowed tools: preview_context" in str(excinfo.value)
    events = [event for event in service.audit.events if event["event"] == "agents.tool_denied"]
    assert events[-1]["agent"] == "context"
    assert events[-1]["tool"] == "build_plan"
    assert events[-1]["reason"] == "not_in_allow_list"
    counters = service.telemetry.snapshot(tenant_id="contoso", user_id="u_482")
    assert counters["tool_denials"] == 1
    assert service.audit.verify(tenant_id="contoso", user_id="u_482")["valid"] is True

    # An allowed call works through the same box.
    packet = box.call("context", "preview_context", message=MEMORY_MESSAGE)
    assert packet["context_hash"]
    assert box.calls[-1] == {"agent": "context", "tool": "preview_context"}


def test_unknown_agent_and_unregistered_tool_are_also_denied():
    service = make_service()
    box = AgentToolbox(service, tenant_id="contoso", user_id="u_482")
    with pytest.raises(ToolNotAllowedError, match="Unknown agent"):
        box.call("intruder", "secret_guard", text="hello")
    del box._handlers["secret_guard"]
    with pytest.raises(ToolNotAllowedError, match="not registered"):
        box.call("policy", "secret_guard", text="hello")
    reasons = [event["reason"] for event in service.audit.events if event["event"] == "agents.tool_denied"]
    assert reasons == ["unknown_agent", "not_registered"]
    assert service.telemetry.snapshot(tenant_id="contoso", user_id="u_482")["tool_denials"] == 2


def test_http_tool_check_reports_allowed_and_denied_with_audit():
    client = make_client()
    allowed = client.post(
        "/v1/agents/tools/check", headers=HEADERS, json={"agent": "policy", "tool": "secret_guard"}
    )
    assert allowed.status_code == 200
    ok = allowed.json()
    assert ok["allowed"] is True
    assert ok["credential"] == "policy:guardrail"
    assert ok["allow_list"] == ["secret_guard"]
    assert "Allowed" in ok["detail"]

    denied = client.post(
        "/v1/agents/tools/check", headers=HEADERS, json={"agent": "context", "tool": "build_plan"}
    )
    assert denied.status_code == 200
    no = denied.json()
    assert no["allowed"] is False
    assert no["credential"] == "memory:read-only"
    assert no["allow_list"] == ["preview_context"]
    assert "Denied" in no["detail"] and "build_plan" in no["detail"]

    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    assert audit[0]["event"] == "agents.tool_denied"
    assert audit[0]["agent"] == "context" and audit[0]["tool"] == "build_plan"
    usage = client.get("/v1/usage", headers=HEADERS).json()
    assert usage["counters"]["tool_denials"] == 1

    unknown = client.post(
        "/v1/agents/tools/check", headers=HEADERS, json={"agent": "ghost", "tool": "build_plan"}
    )
    assert unknown.status_code == 400
    assert "Unknown agent" in unknown.json()["detail"]
    assert client.post(
        "/v1/agents/tools/check", json={"agent": "policy", "tool": "secret_guard"}
    ).status_code == 422


def test_roster_exposes_credentials_tool_policy_and_parallel_protocol():
    body = team_roster()
    assert body["orchestrator_version"] == "2"
    assert body["max_depth"] == 1
    assert body["helper"]["id"] == "memory.helper"
    assert body["helper"]["credential"] == "memory:read-only"
    for agent in body["team"]:
        assert agent["credential"]
    assert body["tool_policy"]["mode"] == "per-agent allow-list"
    assert body["tool_policy"]["credentials"]["planner"] == "planner:propose-only"
    assert "parallel" in body["protocol"]
    assert any("allow-list" in line for line in body["safety"])


def test_check_agent_tool_direct_and_audit_event_stays_valid():
    service = make_service()
    result = check_agent_tool(
        service,
        tenant_id="contoso",
        user_id="u_482",
        agent="synthesizer",
        tool="build_plan",
    )
    assert result["allowed"] is False
    assert service.audit.verify(tenant_id="contoso", user_id="u_482")["valid"] is True
    # The audit event is JSON-serializable, like every other event.
    assert json.loads(json.dumps(service.audit.events[-1], default=str))["event"] == "agents.tool_denied"
