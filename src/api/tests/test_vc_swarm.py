"""VC swarm and founder feature tests (v1.8.0: 50 critics, 50 features)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.founder_os import FEATURE_BY_ID, FEATURES
from app.main import create_app
from app.service import MemoryService
from app.store import InMemoryStore
from app.vc_swarm import CRITICS, swarm_roster

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}
OTHER = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_999"}


def make_client() -> TestClient:
    return TestClient(create_app(service=MemoryService(InMemoryStore())))


def run_feature(client: TestClient, feature_id: str, inputs: dict | None = None, headers: dict | None = None) -> dict:
    response = client.post(f"/v1/vc/features/{feature_id}/run", headers=headers or HEADERS, json={"inputs": inputs or {}})
    assert response.status_code == 200, response.text
    return response.json()


# --- Roster and catalog -------------------------------------------------------


def test_swarm_roster_has_50_valid_critics_covering_all_50_features():
    data = swarm_roster()
    assert data["critics"] == 50
    assert data["features"] == 50
    assert len(data["roster"]) == 50
    assert len(CRITICS) == 50
    ids = [critic["id"] for critic in data["roster"]]
    assert ids == [f"C{i:02d}" for i in range(1, 51)]
    demanded: set[str] = set()
    for critic in CRITICS:
        assert critic["severity"] in ("high", "medium", "low")
        assert 0.5 <= critic["conviction"] <= 1.0
        assert len(critic["criticism"]) >= 40
        assert len(critic["demands"]) == 2
        assert len(set(critic["demands"])) == 2
        for feature_id in critic["demands"]:
            assert feature_id in FEATURE_BY_ID
            demanded.add(feature_id)
    assert demanded == set(FEATURE_BY_ID)
    assert sum(1 for critic in CRITICS if critic["severity"] == "high") >= 15


def test_feature_catalog_has_50_entries_with_metadata_and_unique_rows():
    response = make_client().get("/v1/vc/features")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 50
    assert len(data["features"]) == 50
    assert len(FEATURES) == 50
    assert [row["id"] for row in data["features"]] == [f"V{i:02d}" for i in range(1, 51)]
    assert [row["feature_id"] for row in data["features"]] == [f"F{i}" for i in range(51, 101)]
    for row in data["features"]:
        assert row["title"] and row["category"] and row["rationale"]
        assert row["pillar"] in ("P1", "P2", "P3", "P4", "P5", "P6")
        assert row["status"].startswith("✅ shipped")


# --- Swarm review -------------------------------------------------------------


def test_critique_returns_50_reviews_ranked_features_and_audit():
    assert FEATURE_BY_ID["V22"]["handler"] is not None
    client = make_client()
    response = client.post("/v1/vc/critique", headers=HEADERS, json={"focus": ""})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["critics_total"] == 50
    assert len(data["critics"]) == 50
    assert len(data["features"]) == 50
    assert data["run_id"].startswith("vcs_")
    assert [row["rank"] for row in data["features"]] == list(range(1, 51))
    scores = [row["demand_score"] for row in data["features"]]
    assert scores == sorted(scores, reverse=True)
    assert all(score > 0 for score in scores)
    assert all(row["demanded_by"] for row in data["features"])
    assert data["top_features"] == [row["id"] for row in data["features"][:3]]
    assert data["by_severity"]["high"] >= 15
    assert "audit chain valid" in data["verdict"]
    assert "not verified" in data["verdict"].lower()
    assert "not verified" in data["caveat"].lower()
    # Audit event and counters.
    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    events = [e for e in audit if e["event"] == "vc.swarm.run"]
    assert len(events) == 1
    assert events[0]["critics"] == 50
    assert events[0]["run_id"] == data["run_id"]
    usage = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert usage["vc_swarm_runs"] == 1
    assert usage["vc_critic_reviews"] == 50
    chain = client.get("/v1/memory/audit/verify", headers=HEADERS).json()
    assert chain["valid"] is True


def test_focus_boosts_matching_critics_and_demands():
    client = make_client()
    base = client.post("/v1/vc/critique", headers=HEADERS, json={}).json()
    focused = client.post("/v1/vc/critique", headers=HEADERS, json={"focus": "traction"}).json()
    assert focused["focus"] == "traction"
    assert focused["focus_matches"] >= 1
    assert focused["critics"][0]["focus_match"] is True
    assert focused["critics"][0]["id"] == "C50"  # only critic whose text says traction
    assert "Focus 'traction'" in focused["verdict"]
    base_scores = {row["id"]: row["demand_score"] for row in base["features"]}
    focus_scores = {row["id"]: row["demand_score"] for row in focused["features"]}
    assert focus_scores["V03"] > base_scores["V03"]
    assert focus_scores["V50"] > base_scores["V50"]
    # A feature not demanded by the matching critic keeps its score.
    assert focus_scores["V02"] == base_scores["V02"]


def test_critique_validates_focus_and_isolates_audit_per_user():
    client = make_client()
    too_long = client.post("/v1/vc/critique", headers=HEADERS, json={"focus": "x" * 201})
    assert too_long.status_code == 422
    client.post("/v1/vc/critique", headers=HEADERS, json={"focus": "security"})
    other_audit = client.get("/v1/memory/audit", headers=OTHER).json()
    assert not any(e["event"] == "vc.swarm.run" for e in other_audit)
    other_usage = client.get("/v1/usage", headers=OTHER).json()["counters"]
    assert other_usage["vc_swarm_runs"] == 0
    missing = client.post("/v1/vc/critique", json={})
    assert missing.status_code == 422


# --- Every feature runs -------------------------------------------------------


def test_every_feature_runs_with_defaults_and_returns_a_structured_result():
    client = make_client()
    for feature in FEATURES:
        data = run_feature(client, feature["id"])
        assert data["feature"]["id"] == feature["id"]
        assert data["feature"]["feature_id"] == feature["feature_id"]
        assert data["headline"]
        assert data["summary"]
        assert isinstance(data["items"], list) and len(data["items"]) >= 1, feature["id"]
        assert isinstance(data["metrics"], dict) and len(data["metrics"]) >= 1, feature["id"]
        assert data["caveat"]
        assert data["generated_at"]


def test_every_feature_produces_a_readable_artifact_or_items_with_data():
    client = make_client()
    client.post("/v1/memory/remember", headers=HEADERS, json={"type": "profile", "key": "currency", "content": "I prefer EUR currency and short answers."})
    for feature in FEATURES:
        data = run_feature(client, feature["id"])
        assert data["headline"] and data["summary"]
        assert data["items"] or data["artifact"] is not None or data["metrics"], feature["id"]


def test_unknown_feature_is_404_and_bad_inputs_fall_back():
    client = make_client()
    assert client.post("/v1/vc/features/V99/run", headers=HEADERS, json={"inputs": {}}).status_code == 404
    assert client.post("/v1/vc/features/nope/run", headers=HEADERS, json={"inputs": {}}).status_code == 404
    data = run_feature(client, "V06", {"seats": "lots", "price_per_seat": None, "tokens_per_turn": -5})
    assert data["metrics"]["monthly_revenue"] > 0
    assert data["metrics"]["monthly_cost"] > 0


# --- Targeted feature behavior ------------------------------------------------


def test_evidence_ledger_and_claim_linter_are_honest():
    client = make_client()
    ledger = run_feature(client, "V01")
    assert ledger["metrics"]["unverified"] >= 2
    statuses = {row["claim"]: row["status"] for row in ledger["items"]}
    assert "not verified" in " ".join(statuses.values())
    assert any(row["status"] in ("verified locally", "counted in release gate") for row in ledger["items"])

    lint = run_feature(client, "V02", {"text": "SOC 2 certified, 99.9% uptime and live Azure proof for hundreds of customers."})
    assert lint["metrics"]["flags"] >= 4
    assert "SOC 2" not in lint["artifact"] or "readiness" in lint["artifact"]
    assert "not verified" in lint["summary"] or "claims" in lint["summary"]
    clean = run_feature(client, "V02", {"text": "A local reference stack with honest gaps."})
    assert clean["metrics"]["flags"] == 0
    assert clean["metrics"]["clear"] is True


def test_pricing_quote_and_roi_math_with_assumptions():
    client = make_client()
    pricing = run_feature(client, "V06", {"seats": 100, "price_per_seat": 20, "turns_per_user_day": 10, "tokens_per_turn": 1000, "token_cost_per_1k": 0.01, "fixed_monthly": 500})
    # revenue 2000; variable 100*30*10*1*0.01 = 300; fixed 500 -> margin 60%
    assert pricing["metrics"]["monthly_revenue"] == 2000
    assert pricing["metrics"]["monthly_cost"] == 800
    assert pricing["metrics"]["gross_profit"] == 1200
    assert pricing["metrics"]["gross_margin_pct"] == 60.0
    assert any("seats=" in row for row in pricing["assumptions"])

    quote = run_feature(client, "V09", {"customer": "Fabrikam", "seats": 50, "price_per_seat": 100, "term_months": 12, "discount_pct": 10})
    assert quote["metrics"]["total"] == 54000.0
    assert "Fabrikam" in quote["artifact"]
    assert "not a binding offer" in quote["artifact"]

    roi = run_feature(client, "V40", {"users": 100, "hourly_cost": 50, "minutes_saved_per_user_week": 60, "price_per_user": 20, "implementation_cost": 6000, "audit_hours_saved_month": 10, "audit_hourly_rate": 100})
    # staff 100*1*50*4.33 = 21650; audit 1000; license 2000 -> net 20650; payback 6000/20650
    assert roi["metrics"]["net_monthly"] == 20650.0
    assert roi["metrics"]["payback_months"] == 0.3
    assert roi["metrics"]["assumptions_only"] is True

    scenarios = run_feature(client, "V08")
    assert len(scenarios["items"]) == 3
    guard = run_feature(client, "V10")
    assert guard["metrics"]["gaps"] >= 1


def test_residency_guard_and_redaction_scanner():
    client = make_client()
    allowed = run_feature(client, "V12", {"residency": "EU", "region": "swedencentral"})
    assert allowed["metrics"]["allowed"] is True
    corrected = run_feature(client, "V12", {"residency": "EU", "region": "eastus"})
    assert corrected["metrics"]["allowed"] is False
    assert corrected["metrics"]["corrected"] is True
    assert "use swedencentral" in corrected["headline"]
    default = run_feature(client, "V12", {"residency": "US"})
    assert default["metrics"]["allowed"] is True
    unknown = run_feature(client, "V12", {"residency": "MARS", "region": "x"})
    assert unknown["metrics"]["allowed"] is False
    assert unknown["metrics"]["unknown_area"] is True

    redacted = run_feature(client, "V13", {"text": "Email alex@example.com, call +1 555 010 2222, card 4111 1111 1111 1111."})
    assert redacted["metrics"]["email"] == 1
    assert redacted["metrics"]["card_like"] == 1
    assert redacted["metrics"]["phone"] >= 1
    assert "alex@example.com" not in redacted["artifact"]
    assert "4111" not in redacted["artifact"]
    assert "[EMAIL]" in redacted["artifact"]
    clean = run_feature(client, "V13", {"text": "No personal data here."})
    assert clean["metrics"]["total_redacted"] == 0


def test_memory_quality_duplicates_contradictions_retention_and_portability():
    client = make_client()
    empty = run_feature(client, "V26")
    assert empty["metrics"]["score"] == 0
    first = client.post("/v1/memory/remember", headers=HEADERS, json={"type": "profile", "key": "currency", "content": "I always prefer EUR currency for all invoices", "ttl_days": 1}).json()
    client.post("/v1/memory/remember", headers=HEADERS, json={"type": "profile", "key": "currency_copy", "content": "I always prefer EUR currency for all invoices"})
    client.post("/v1/memory/remember", headers=HEADERS, json={"type": "procedure", "key": "p1", "content": "I always prefer EUR currency when travelling"})
    client.post("/v1/memory/remember", headers=HEADERS, json={"type": "procedure", "key": "p2", "content": "I never prefer EUR currency when travelling"})

    quality = run_feature(client, "V26")
    assert 0 < quality["metrics"]["score"] <= 100
    assert quality["metrics"]["items"] >= 4

    dupes = run_feature(client, "V27")
    assert dupes["metrics"]["candidates"] >= 1
    assert any("overlap" in row.get("reason", "") or "same type" in row.get("reason", "") for row in dupes["items"])

    contradictions = run_feature(client, "V28", {})
    assert contradictions["metrics"]["candidates"] >= 1
    assert any("opposing" in row.get("reason", "") or "same key" in row.get("reason", "") for row in contradictions["items"])

    retention = run_feature(client, "V29", {"days": 2})
    assert retention["metrics"]["expiring"] >= 1
    assert any(row["type"] == "profile" for row in retention["items"])

    envelope = run_feature(client, "V30")
    assert envelope["metrics"]["items"] >= 4
    assert envelope["metrics"]["checksum"]
    import json

    parsed = json.loads(envelope["artifact"])
    assert parsed["schema_version"] == "ecosphere.memory.v1"
    assert len(parsed["payload"]["items"]) == envelope["metrics"]["items"]

    # Import into a different user under the same tenant: additive and audited.
    imported = run_feature(client, "V30", {"envelope": parsed}, headers=OTHER)
    assert imported["metrics"]["imported"] == envelope["metrics"]["items"]
    assert imported["metrics"]["errors"] == 0
    other_items = client.get("/v1/memory/items", headers=OTHER).json()
    first_by_type_key = {(row["type"], row["key"]) for row in other_items}
    assert ("profile", "currency") in first_by_type_key
    other_audit = client.get("/v1/memory/audit", headers=OTHER).json()
    assert any(e["event"] == "memory.import" for e in other_audit)
    # Original user stays isolated.
    assert all(row["tenant_id"] == "contoso" and row["user_id"] == "u_482" for row in parsed["payload"]["items"])
    assert len(client.get("/v1/memory/items", headers=HEADERS).json()) == 4
    bad = run_feature(client, "V30", {"envelope": {"payload": {"items": "nope"}}})
    assert bad["metrics"]["valid"] is False
    bad_row = run_feature(client, "V30", {"envelope": {"payload": {"items": ["not-an-object", {"type": "profile", "content": "password=hunter2"}]}}})
    assert bad_row["metrics"]["imported"] == 0
    assert bad_row["metrics"]["errors"] == 2

    # Remember id was ttl 1 day; the item exists in export.
    assert first["id"]


def test_governance_features_read_live_state():
    client = make_client()
    lint = run_feature(client, "V21")
    assert lint["metrics"]["pass"] is True
    assert lint["metrics"]["violations"] == 0
    assert lint["metrics"]["agents"] == 6

    # Create a plan, then approve it as a second user.
    plan = client.post("/v1/cloud/plan", headers=HEADERS, json={"request": "We need a chat assistant for 800 users in the EU with private networking"}).json()
    queue = run_feature(client, "V23")
    assert queue["metrics"]["pending"] == 1
    assert any(row.get("plan_hash") == plan["plan_hash"] for row in queue["items"])
    approval = client.post("/v1/cloud/plan/approve", headers=HEADERS, json={"plan_hash": plan["plan_hash"], "approver": "u_999", "decision": "approve", "reason": "ok"})
    assert approval.status_code == 200
    queue = run_feature(client, "V23")
    assert queue["metrics"]["pending"] == 0
    assert queue["metrics"]["approved"] == 1

    # Denied tool call and a team run are counted and appear in the audit report.
    denied = client.post("/v1/agents/tools/check", headers=HEADERS, json={"agent": "context", "tool": "build_plan"})
    assert denied.status_code == 200 and denied.json()["allowed"] is False
    team_run = client.post("/v1/agents/run", headers=HEADERS, json={"message": "I prefer EUR currency and short answers."})
    assert team_run.status_code == 200
    report = run_feature(client, "V22")
    assert report["metrics"]["tool_denials"] == 1
    assert any(row.get("denied_tool") == "build_plan" for row in report["items"])
    assert any("run_id" in row for row in report["items"])

    # Eval gate runs from the repo evals directory.
    evals = run_feature(client, "V24")
    assert evals["metrics"]["available"] is True
    assert evals["metrics"]["gate"] == "pass"
    assert evals["metrics"]["passed"] == evals["metrics"]["total"]

    # Trace export includes the checkpoint saved by a team run.
    run = client.post("/v1/agents/run", headers=HEADERS, json={"message": "I prefer EUR currency and short answers."})
    assert run.status_code == 200
    trace = run_feature(client, "V25")
    assert trace["metrics"]["audit_runs"] >= 1
    assert trace["metrics"]["checkpoints"] >= 1
    runs = client.get("/v1/agents/runs", headers=HEADERS).json()["runs"]
    assert runs
    assert any(row.get("run_id") == runs[0]["run_id"] for row in trace["items"])


def test_rate_limit_simulation_and_ops_features():
    client = make_client()
    allowed = run_feature(client, "V19", {"limit": 10, "turns_today": 4})
    assert allowed["metrics"]["blocked"] is False
    assert allowed["metrics"]["remaining"] == 6
    blocked = run_feature(client, "V19", {"limit": 10, "turns_today": 10})
    assert blocked["metrics"]["blocked"] is True
    assert blocked["metrics"]["remaining"] == 0
    assert "429" in blocked["headline"]
    no_limit = run_feature(client, "V19", {"limit": 0, "turns_today": 999})
    assert no_limit["metrics"]["blocked"] is False
    assert no_limit["metrics"]["remaining"] is None

    slo = run_feature(client, "V16")
    assert slo["metrics"]["ok"] >= 3
    assert slo["metrics"]["warn"] >= 1
    runbook = run_feature(client, "V17")
    assert runbook["metrics"]["phases"] == 6
    backup = run_feature(client, "V18")
    assert backup["metrics"]["rpo_minutes"] == 5 and backup["metrics"]["drill_recorded"] is False
    deps = run_feature(client, "V20")
    assert deps["metrics"]["total"] == 6
    assert deps["metrics"]["enabled"] >= 3


def test_api_capability_map_counts_real_paths_and_tools_emit_artifacts():
    client = make_client()
    map_result = run_feature(client, "V32")
    paths = client.get("/openapi.json").json()["paths"]
    assert map_result["metrics"]["paths"] == len(paths)
    assert map_result["metrics"]["groups"] >= 6
    assert "vc swarm" in map_result["artifact"].lower() or "/v1/vc/critique" in map_result["artifact"]

    quickstart = run_feature(client, "V31", {"base_url": "https://example.test/"})
    assert "https://example.test/healthz" in quickstart["artifact"]
    assert "/v1/vc/critique" in quickstart["artifact"]
    sdk = run_feature(client, "V33")
    assert "def remember" in sdk["artifact"] and "export const recall" in sdk["artifact"]
    curls = run_feature(client, "V34")
    assert curls["metrics"]["commands"] == 7
    assert curls["artifact"].startswith("#!/usr/bin/env bash")
    errors = run_feature(client, "V35")
    assert errors["metrics"]["codes"] == 8


def test_sales_growth_and_pitch_features_keep_gaps_visible():
    client = make_client()
    pilot = run_feature(client, "V36", {"days": 30, "goal": "audit proof"})
    assert pilot["metrics"]["weeks"] == 5
    assert len(pilot["items"]) == 5
    brief = run_feature(client, "V37", {"role": "ciso"})
    assert "CISO" in brief["headline"]
    assert "Not verified" in brief["artifact"]
    pack = run_feature(client, "V38")
    assert pack["metrics"]["gaps"] >= 3
    assert any(row["item"] == "pen test report" and row["status"] == "gap" for row in pack["items"])
    procurement = run_feature(client, "V39")
    assert procurement["metrics"]["gaps"] >= 5
    positioning = run_feature(client, "V41", {"segment": "healthcare platform teams"})
    assert "healthcare platform teams" in positioning["artifact"]
    assert positioning["metrics"]["words"] >= 30
    launch = run_feature(client, "V42")
    assert launch["metrics"]["total"] == 11
    assert launch["metrics"]["present"] >= 8
    calendar = run_feature(client, "V43")
    assert calendar["metrics"]["days"] == 14
    directory = run_feature(client, "V44")
    assert directory["metrics"]["clients"] == 6
    assert directory["metrics"]["artifacts_present"] >= 4
    kit = run_feature(client, "V45")
    assert kit["metrics"]["steps"] == 5
    demo = run_feature(client, "V46")
    assert demo["metrics"]["steps"] == 12 and demo["metrics"]["tabs"] == 10
    onboarding = run_feature(client, "V47")
    assert onboarding["metrics"]["total"] == 7
    audit = run_feature(client, "V48")
    assert audit["metrics"]["passed"] >= 5
    assert any(row["check"].startswith("full WCAG") and row["passed"] is False for row in audit["items"])
    mobile = run_feature(client, "V49")
    assert mobile["metrics"]["done"] >= 3
    deck = run_feature(client, "V50", {"criticism": "No live traction yet."})
    assert deck["metrics"]["slides"] == 12
    assert "No live traction yet." in deck["artifact"]
    assert "not verified" in deck["caveat"].lower()


def test_vc_routes_are_in_openapi_and_health_version():
    client = make_client()
    paths = client.get("/openapi.json").json()["paths"]
    for path in ("/v1/vc/swarm", "/v1/vc/critique", "/v1/vc/features", "/v1/vc/features/{feature_id}/run"):
        assert path in paths
    health = client.get("/healthz").json()
    assert health["status"] == "ok"
    assert health["version"] == "2.0.0"
