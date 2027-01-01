"""Architecture swarm tests (v1.9.0: 60 architecture agents, 30 demands)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.arch_swarm import AGENTS, DEMAND_BY_ID, DEMANDS, run_review, swarm_roster
from app.main import create_app
from app.service import MemoryService
from app.store import InMemoryStore

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}
OTHER = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_999"}
ROOT = Path(__file__).resolve().parents[3]


def make_client() -> TestClient:
    return TestClient(create_app(service=MemoryService(InMemoryStore())))


def test_roster_has_60_agents_12_disciplines_and_all_30_demands_covered():
    data = swarm_roster()
    assert data["agents"] == 60
    assert data["demands"] == 30
    assert len(data["roster"]) == 60
    assert len(AGENTS) == 60
    assert len(DEMANDS) == 30
    ids = [agent["id"] for agent in data["roster"]]
    assert ids == [f"AR{i:02d}" for i in range(1, 61)]
    names = [agent["name"] for agent in AGENTS]
    assert len(set(names)) == 60
    disciplines: dict[str, int] = {}
    demanded: set[str] = set()
    for agent in AGENTS:
        assert agent["severity"] in ("high", "medium", "low")
        assert 0.5 <= agent["conviction"] <= 1.0
        assert len(agent["finding"]) >= 40
        assert len(agent["demands"]) == 2
        assert len(set(agent["demands"])) == 2
        disciplines[agent["discipline"]] = disciplines.get(agent["discipline"], 0) + 1
        for demand_id in agent["demands"]:
            assert demand_id in DEMAND_BY_ID
            demanded.add(demand_id)
    assert len(disciplines) == 12
    assert set(disciplines.values()) == {5}
    assert demanded == set(DEMAND_BY_ID)
    assert sum(1 for agent in AGENTS if agent["severity"] == "high") >= 20
    assert data["disciplines"] == disciplines


def test_demand_catalog_has_honest_shipped_and_proposed_split_with_real_paths():
    shipped = [row for row in DEMANDS if row["status"] == "shipped"]
    proposed = [row for row in DEMANDS if row["status"] == "proposed"]
    assert len(shipped) == 25
    assert len(proposed) == 5
    assert [row["id"] for row in DEMANDS] == [f"A{i:02d}" for i in range(1, 31)]
    for row in DEMANDS:
        assert row["title"] and row["area"] and row["why"]
        assert row["pillar"] in ("P1", "P2", "P3", "P4", "P5", "P6")
        assert row["status"] in ("shipped", "proposed")
    for row in shipped:
        doc = row["doc"]
        if doc.startswith("docs/") or doc.startswith("src/"):
            assert (ROOT / doc).exists(), doc
    for row in proposed:
        assert row["status"] == "proposed"
    # Every proposal is demanded and every shipped demand names a real file.
    demanded = {d for agent in AGENTS for d in agent["demands"]}
    for row in DEMANDS:
        assert row["id"] in demanded


def test_arch_swarm_endpoint_and_review_rank_30_demands_with_audit():
    client = make_client()
    roster = client.get("/v1/arch/swarm", headers=HEADERS)
    assert roster.status_code == 200
    assert roster.json()["agents"] == 60
    assert len(roster.json()["demand_catalog"]) == 30

    response = client.post("/v1/arch/review", headers=HEADERS, json={"focus": ""})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["agents_total"] == 60
    assert data["demands_total"] == 30
    assert len(data["agents"]) == 60
    assert len(data["demands"]) == 30
    assert data["run_id"].startswith("ars_")
    assert [row["rank"] for row in data["demands"]] == list(range(1, 31))
    scores = [row["demand_score"] for row in data["demands"]]
    assert scores == sorted(scores, reverse=True)
    assert all(score > 0 for score in scores)
    assert all(row["demanded_by"] for row in data["demands"])
    assert data["top_demands"] == [row["id"] for row in data["demands"][:3]]
    assert data["by_severity"]["high"] >= 20
    assert data["by_severity"]["high"] + data["by_severity"]["medium"] + data["by_severity"]["low"] == 60
    assert len(data["by_discipline"]) == 12
    assert "60 architecture agents" in data["verdict"]
    assert "audit chain valid" in data["verdict"]
    assert "not verified" in data["verdict"].lower()
    assert "proposed" in data["verdict"].lower()

    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    events = [e for e in audit if e["event"] == "arch.swarm.run"]
    assert len(events) == 1
    assert events[0]["agents"] == 60
    assert events[0]["run_id"] == data["run_id"]
    assert events[0]["top_demand"] == data["top_demands"][0]
    usage = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert usage["arch_swarm_runs"] == 1
    assert usage["arch_agent_reviews"] == 60
    chain = client.get("/v1/memory/audit/verify", headers=HEADERS).json()
    assert chain["valid"] is True


def test_focus_boosts_matching_agents_and_their_demands_only():
    client = make_client()
    base = client.post("/v1/arch/review", headers=HEADERS, json={}).json()
    focused = client.post("/v1/arch/review", headers=HEADERS, json={"focus": "A25"}).json()
    assert focused["focus"] == "A25"
    assert focused["focus_matches"] >= 2
    assert focused["agents"][0]["focus_match"] is True
    assert "Focus 'A25'" in focused["verdict"]
    base_scores = {row["id"]: row["demand_score"] for row in base["demands"]}
    focus_scores = {row["id"]: row["demand_score"] for row in focused["demands"]}
    assert focus_scores["A25"] > base_scores["A25"]
    # Agents that demand A25 also demand A17, A29, or A30; one of those rises too.
    assert any(focus_scores[d] > base_scores[d] for d in ("A17", "A29", "A30"))
    # A demand from no matching agent is unchanged.
    assert focus_scores["A01"] == base_scores["A01"]

    # A discipline focus matches every agent in that discipline.
    memory = client.post("/v1/arch/review", headers=HEADERS, json={"focus": "memory"}).json()
    assert memory["focus_matches"] >= 5
    top = memory["agents"][0]
    assert "memory" in (top["finding"] + " " + top["discipline"] + " " + top["role"]).lower()


def test_review_validates_focus_and_isolates_audit_and_counters_per_user():
    client = make_client()
    too_long = client.post("/v1/arch/review", headers=HEADERS, json={"focus": "x" * 201})
    assert too_long.status_code == 422
    missing = client.post("/v1/arch/review", json={})
    assert missing.status_code == 422
    client.post("/v1/arch/review", headers=HEADERS, json={"focus": "protocols"})
    other_audit = client.get("/v1/memory/audit", headers=OTHER).json()
    assert not any(e["event"] == "arch.swarm.run" for e in other_audit)
    other_usage = client.get("/v1/usage", headers=OTHER).json()["counters"]
    assert other_usage["arch_swarm_runs"] == 0
    assert other_usage["arch_agent_reviews"] == 0


def test_arch_routes_are_in_openapi_and_docs_are_wired():
    client = make_client()
    paths = client.get("/openapi.json").json()["paths"]
    for path in ("/v1/arch/swarm", "/v1/arch/review"):
        assert path in paths
    # 31 paths in v1.9.0 plus 11 interoperability, streaming, webhook, and OTel paths,
    # plus 6 learning-lab, progress, timed-mock, and setup-simulator paths.
    assert len(paths) == 48, sorted(paths)
    hld = (ROOT / "docs/architecture/hld.md").read_text(encoding="utf-8")
    lld = (ROOT / "docs/architecture/lld.md").read_text(encoding="utf-8")
    concepts = (ROOT / "docs/architecture/agent-concepts.md").read_text(encoding="utf-8")
    swarm = (ROOT / "docs/architecture-swarm.md").read_text(encoding="utf-8")
    for marker in ("C4 level 1: system context", "C4 level 2: containers", "C4 level 3: components", "trust boundaries", "stateDiagram-v2"):
        assert marker in hld, marker
    for marker in ("erDiagram", "Recall scoring", "Context packet assembly", "Multi-agent orchestrator", "Checkpoint save and resume", "Audit hash chain", "MCP tool call path", "Plan approval state machine", "Eval gate flow"):
        assert marker in lld, marker
    for marker in ("ReAct", "A2A", "Entra Agent ID", "OpenTelemetry GenAI", "LLM-as-judge", "MCP", "Not shipped", "Proposed"):
        assert marker in concepts, marker
    for marker in ("60 agents", "AR01", "AR60", "A01", "A30", "/v1/arch/review", "Shipped in v2.0.0", "Proposed (5)"):
        assert marker in swarm, marker
    assert hld.count("```mermaid") >= 8
    assert lld.count("```mermaid") >= 10
    assert concepts.count("```mermaid") >= 1
    panel = (ROOT / "src/api/console-ui/src/components/ArchPanel.jsx").read_text(encoding="utf-8")
    for marker in ("Run 60 architects", "/v1/arch/review", "/v1/arch/swarm", "arch-agent", "arch-demand", "proposed"):
        assert marker in panel, marker


def test_run_review_is_deterministic_for_the_same_snapshot():
    client = make_client()
    # Audit rows are written between runs, so compare the demand scores only.
    first = client.post("/v1/arch/review", headers=HEADERS, json={}).json()
    second = client.post("/v1/arch/review", headers=HEADERS, json={}).json()
    assert [row["demand_score"] for row in first["demands"]] == [row["demand_score"] for row in second["demands"]]
    assert first["top_demands"] == second["top_demands"]
    assert first["run_id"] != second["run_id"]
    assert callable(run_review)
