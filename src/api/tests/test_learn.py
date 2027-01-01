"""Learning labs and setup simulator tests (AZ-304 / AZ-305 study mode)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.learn import LAB_BY_ID, LABS, MOCK_SCENARIO, RULES, SCENARIOS
from app.main import create_app
from app.service import MemoryService
from app.store import InMemoryStore

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}
OTHER = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_999"}


def make_client() -> TestClient:
    return TestClient(create_app(service=MemoryService(InMemoryStore())))


def run_lab(
    client: TestClient,
    lab_id: str,
    answer: str = "",
    headers: dict | None = None,
    answers: dict | None = None,
) -> dict:
    payload: dict = {"answer": answer}
    if answers is not None:
        payload["answers"] = answers
    response = client.post(f"/v1/learn/labs/{lab_id}/run", headers=headers or HEADERS, json=payload)
    assert response.status_code == 200, response.text
    return response.json()


# --- Catalog ------------------------------------------------------------------


def test_catalog_lists_labs_scenarios_exam_facts_and_hides_answers():
    client = make_client()
    response = client.get("/v1/learn", headers=HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["version"]
    assert len(LABS) == 17
    assert len(data["labs"]) == 17
    assert [lab["id"] for lab in data["labs"]] == [f"L{i:02d}" for i in range(1, 18)]
    assert sum(1 for lab in data["labs"] if lab["type"] == "hands-on") == 5
    assert sum(1 for lab in data["labs"] if lab["type"] == "drill") == 10
    assert sum(1 for lab in data["labs"] if lab["type"] == "case-study") == 2
    for lab in data["labs"]:
        assert lab["title"] and lab["exam"] and lab["domain"] and lab["summary"] and lab["doc"]
        assert lab["track"] in ("AZ-305", "AZ-104")
        assert lab["minutes"] >= 1 and len(lab["steps"]) >= 1
        assert "answer" not in lab
        assert "verify" not in lab
        if lab["type"] == "drill":
            assert len(lab["options"]) >= 2
            assert all(option["id"] and option["label"] for option in lab["options"])
        if lab["type"] == "case-study":
            assert len(lab["questions"]) == 4
            assert lab["domain"] in lab["domains"] and len(lab["domains"]) == 4
            for question in lab["questions"]:
                assert question["id"] and question["prompt"] and question["domain"]
                assert len(question["options"]) == 4
                assert "answer" not in question
                assert "explanation" not in question
    az104 = [lab for lab in data["labs"] if lab["track"] == "AZ-104"]
    assert [lab["id"] for lab in az104] == ["L11", "L12", "L13", "L14", "L15"]
    assert all(lab["type"] == "drill" and "AZ-104" in lab["exam"] for lab in az104)
    az305 = [lab["id"] for lab in data["labs"] if lab["track"] == "AZ-305"]
    assert az305 == [f"L{i:02d}" for i in range(1, 11)] + ["L16", "L17"]
    assert [lab["id"] for lab in data["labs"] if lab["type"] == "case-study"] == ["L16", "L17"]
    mock = data["mock"]
    assert mock["id"] == "mock-az305-01"
    assert mock["title"] == "Tailwind Health timed mock"
    assert mock["minutes"] == 15 and mock["time_limit_seconds"] == 900
    assert mock["question_count"] == 6
    assert "questions" not in mock
    # The answer key stays in the module, not on the wire.
    for option in LAB_BY_ID["L06"]["options"]:
        assert option["id"] in ("lrs", "zrs", "grs", "gzrs")

    assert data["exam"]["az-304"]["status"] == "retired on 2022-03-31"
    assert "AZ-305" in data["exam"]["az-304"]["replacement"]
    assert "AZ-104" in data["exam"]["az-304"]["prerequisites"]
    assert "AZ-204" in data["exam"]["az-304"]["prerequisites"]
    assert "not required" in data["exam"]["az-304"]["prerequisites"]
    assert "no retirement date" in data["exam"]["az-305"]["status"]
    assert len(data["exam"]["az-305"]["domains"]) == 4
    assert len(data["tracks"]) == 4
    assert [scenario["id"] for scenario in data["scenarios"]] == [
        "startup-pilot",
        "eu-regulated",
        "over-provisioned",
        "zone-and-region",
    ]
    assert len(SCENARIOS) == 4
    assert len(RULES) == 13
    assert len(data["rules"]) == 13
    assert all(value > 0 for value in data["cost_assumptions"].values())
    assert "not a quote" in data["caveat"].lower()


def test_learn_routes_are_in_openapi():
    client = make_client()
    paths = client.get("/openapi.json").json()["paths"]
    for path in (
        "/v1/learn",
        "/v1/learn/progress",
        "/v1/learn/labs/{lab_id}/run",
        "/v1/learn/mock/start",
        "/v1/learn/mock/{mock_id}/submit",
        "/v1/learn/simulate",
    ):
        assert path in paths


# --- Hands-on labs ------------------------------------------------------------


def test_hands_on_labs_start_incomplete_then_pass_on_real_state():
    client = make_client()
    for lab_id in ("L01", "L02", "L03", "L04", "L05"):
        data = run_lab(client, lab_id)
        assert data["passed"] is False, lab_id
        assert data["score"] < 100
        assert data["feedback"]

    # L01: one active memory item exists.
    created = client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "profile", "key": "currency", "content": "I prefer EUR currency and short answers."},
    )
    assert created.status_code == 201
    l01 = run_lab(client, "L01")
    assert l01["passed"] is True and l01["score"] == 100
    assert "active item" in l01["feedback"]

    # L02: a same-key write supersedes the old item.
    client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "profile", "key": "currency", "content": "From now on I prefer USD currency."},
    )
    l02 = run_lab(client, "L02")
    assert l02["passed"] is True
    assert "superseded" in l02["feedback"]

    # L03: the audit chain is valid and has events.
    l03 = run_lab(client, "L03")
    assert l03["passed"] is True
    assert all(check["ok"] for check in l03["checks"])
    assert "Chain is valid" in l03["feedback"]

    # L04: a secret-like write is refused and counted.
    refused = client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "profile", "content": "password=hunter2"},
    )
    assert refused.status_code == 422
    l04 = run_lab(client, "L04")
    assert l04["passed"] is True
    assert "refusal" in l04["feedback"]

    # L05: a plan exists and a second user approved it.
    plan = client.post(
        "/v1/cloud/plan",
        headers=HEADERS,
        json={"request": "Serve a 7B chat model to 200 employees in the EU, keep cost low."},
    )
    assert plan.status_code == 200
    assert run_lab(client, "L05")["passed"] is False
    approval = client.post(
        "/v1/cloud/plan/approve",
        headers=HEADERS,
        json={"plan_hash": plan.json()["plan_hash"], "approver": "u_999", "decision": "approve", "reason": "ok"},
    )
    assert approval.status_code == 200
    l05 = run_lab(client, "L05")
    assert l05["passed"] is True
    assert len(l05["checks"]) == 2

    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    lab_events = [event for event in audit if event["event"] == "learn.lab.run"]
    assert len(lab_events) == 11
    assert sum(1 for event in lab_events if event["passed"]) == 5
    counters = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert counters["learn_labs_run"] == 11
    assert counters["learn_labs_passed"] == 5
    assert client.get("/v1/memory/audit/verify", headers=HEADERS).json()["valid"] is True


def test_lab_runs_are_isolated_per_user_and_on_chain():
    client = make_client()
    run_lab(client, "L01", headers=OTHER)
    other_audit = client.get("/v1/memory/audit", headers=OTHER).json()
    assert any(event["event"] == "learn.lab.run" for event in other_audit)
    first_audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    assert not any(event["event"] == "learn.lab.run" for event in first_audit)
    first_counters = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert first_counters.get("learn_labs_run", 0) == 0
    assert client.get("/v1/memory/audit/verify", headers=OTHER).json()["valid"] is True
    missing = client.post("/v1/learn/labs/L01/run", json={"answer": ""})
    assert missing.status_code == 422


# --- Design drills ------------------------------------------------------------


def test_drill_labs_grade_answers_and_reject_bad_input():
    client = make_client()
    for lab in LABS:
        if lab["type"] != "drill":
            continue
        correct = lab["answer"]
        good = run_lab(client, lab["id"].lower(), answer=correct)
        assert good["passed"] is True, lab["id"]
        assert good["score"] == 100
        assert good["expected"] == correct
        assert good["explanation"] == lab["explanation"]
        wrong = next(option["id"] for option in lab["options"] if option["id"] != correct)
        bad = run_lab(client, lab["id"], answer=wrong)
        assert bad["passed"] is False
        assert bad["score"] == 0
        assert "Not quite" in bad["feedback"]
        assert bad["expected"] == correct
    missing = client.post("/v1/learn/labs/L06/run", headers=HEADERS, json={"answer": ""})
    assert missing.status_code == 422
    assert "Choose an option" in missing.json()["detail"]
    unknown = client.post("/v1/learn/labs/L06/run", headers=HEADERS, json={"answer": "nope"})
    assert unknown.status_code == 422
    assert "Unknown option" in unknown.json()["detail"]
    not_found = client.post("/v1/learn/labs/L99/run", headers=HEADERS, json={"answer": ""})
    assert not_found.status_code == 404
    assert "Unknown lab" in not_found.json()["detail"]
    unknown_scenario = client.post("/v1/learn/simulate", headers=HEADERS, json={"scenario": "nope"})
    assert unknown_scenario.status_code == 404


# --- Weak-area tracker --------------------------------------------------------


def test_progress_tracker_starts_empty_and_recommends_the_first_lab():
    client = make_client()
    response = client.get("/v1/learn/progress", headers=HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["labs_total"] == 17
    assert data["labs_attempted"] == 0
    assert data["labs_passed"] == 0
    assert data["pass_rate_pct"] == 0
    assert data["weak_areas"] == []
    assert data["untried_labs"] == [f"L{i:02d}" for i in range(1, 18)]
    assert data["next_lab"] == "L01"
    assert "No labs tried yet" in data["summary"]
    assert "not synced to Azure" in data["caveat"]
    assert len(data["areas"]) == 9
    assert all(area["status"] == "not_started" for area in data["areas"])
    assert {track["track"]: track["labs_total"] for track in data["tracks"]} == {"AZ-104": 5, "AZ-305": 12}


def test_progress_tracker_marks_weak_areas_and_clears_them_after_a_pass():
    client = make_client()
    wrong = "owner"  # L11 correct answer is contrib
    assert run_lab(client, "L11", answer=wrong)["passed"] is False
    failed = client.get("/v1/learn/progress", headers=HEADERS).json()
    assert failed["labs_attempted"] == 1
    assert failed["labs_passed"] == 0
    assert failed["pass_rate_pct"] == 0
    assert len(failed["weak_areas"]) == 1
    weak = failed["weak_areas"][0]
    assert weak["track"] == "AZ-104"
    assert weak["domain"] == "Manage Azure identities and governance"
    assert weak["status"] == "weak" and weak["retry_lab"] == "L11"
    assert weak["attempts"] == 1 and weak["last_passed"] is False
    assert failed["next_lab"] == "L11"
    assert "L11" not in failed["untried_labs"]
    az104 = next(track for track in failed["tracks"] if track["track"] == "AZ-104")
    assert az104 == {"track": "AZ-104", "labs_total": 5, "labs_attempted": 1, "labs_passed": 0}

    passed = run_lab(client, "L11", answer="contrib")
    assert passed["passed"] is True and passed["track"] == "AZ-104"
    cleared = client.get("/v1/learn/progress", headers=HEADERS).json()
    assert cleared["labs_attempted"] == 1
    assert cleared["labs_passed"] == 1
    assert cleared["pass_rate_pct"] == 100
    assert cleared["weak_areas"] == []
    assert cleared["next_lab"] == "L01"
    assert "1 of 17 labs passed" in cleared["summary"]
    area = next(area for area in cleared["areas"] if area["domain"] == "Manage Azure identities and governance")
    assert area["status"] == "strong" and area["attempts"] == 2 and area["retry_lab"] is None


def test_progress_tracker_flags_partial_domains_and_ignores_bad_events():
    service = MemoryService(InMemoryStore())
    client = TestClient(create_app(service=service))
    assert run_lab(client, "L01")["passed"] is False
    client.post("/v1/memory/remember", headers=HEADERS, json={"type": "profile", "content": "User prefers EUR currency."})
    assert run_lab(client, "L01")["passed"] is True
    partial = client.get("/v1/learn/progress", headers=HEADERS).json()
    area = next(area for area in partial["areas"] if area["domain"] == "Design data storage solutions")
    assert area["labs_total"] == 2
    assert area["labs_attempted"] == 1 and area["labs_passed"] == 1
    assert area["status"] == "weak" and area["retry_lab"] == "L02"
    assert [weak["domain"] for weak in partial["weak_areas"]] == ["Design data storage solutions"]
    assert partial["next_lab"] == "L02"

    # An unknown lab id in an old event is ignored and does not break the tracker.
    service.audit.record(
        "learn.lab.run", tenant_id="contoso", user_id="u_482", lab_id="L99", kind="drill", passed=True, score=100
    )
    same = client.get("/v1/learn/progress", headers=HEADERS).json()
    assert same["labs_attempted"] == partial["labs_attempted"]
    assert same["labs_passed"] == partial["labs_passed"]
    assert client.get("/v1/learn/progress", headers=OTHER).json()["labs_attempted"] == 0
    assert client.get("/v1/learn/progress").status_code == 422


# --- Case-study labs ----------------------------------------------------------


def test_case_study_labs_grade_each_question_and_hide_answers():
    client = make_client()
    catalog = client.get("/v1/learn", headers=HEADERS).json()
    case_studies = [lab for lab in catalog["labs"] if lab["type"] == "case-study"]
    assert [lab["id"] for lab in case_studies] == ["L16", "L17"]
    for public in case_studies:
        assert public["title"] and public["scenario"] and public["doc"]
        assert len(public["questions"]) == 4
        for question in public["questions"]:
            assert "answer" not in question and "explanation" not in question
    for lab_id in ("L16", "L17"):
        lab = LAB_BY_ID[lab_id]
        answers = {q["id"]: q["answer"] for q in lab["questions"]}
        good = run_lab(client, lab_id, answers=answers)
        assert good["passed"] is True and good["score"] == 100
        assert good["type"] == "case-study" and good["track"] == "AZ-305"
        assert len(good["checks"]) == 4 and all(c["ok"] for c in good["checks"])
        assert good["expected"] == answers
        assert "4 of 4 correct (100%)" in good["feedback"]
        for check in good["checks"]:
            assert check["question_id"] and check["domain"] and check["item"] and check["hint"]
    lab = LAB_BY_ID["L16"]
    answers = {q["id"]: q["answer"] for q in lab["questions"]}
    partial = {qid: value for qid, value in answers.items() if qid != "Q4"}
    partial_result = run_lab(client, "L16", answers=partial)
    assert partial_result["passed"] is False and partial_result["score"] == 75
    assert [c["ok"] for c in partial_result["checks"]] == [True, True, True, False]
    last = partial_result["checks"][-1]
    assert last["question_id"] == "Q4" and last["selected"] is None and last["expected"] == lab["questions"][3]["answer"]
    assert "3 of 4 correct (75%)" in partial_result["feedback"]
    assert "Review the hints and retry." in partial_result["feedback"]
    wrong_option = next(o["id"] for o in lab["questions"][0]["options"] if o["id"] != lab["questions"][0]["answer"])
    wrong = run_lab(client, "L16", answers={"Q1": wrong_option})
    assert wrong["passed"] is False and wrong["score"] == 0
    assert "0 of 4 correct (0%)" in wrong["feedback"]
    mixed = run_lab(client, "L16", answers={"q1": lab["questions"][0]["answer"].upper()})
    assert mixed["score"] == 25 and mixed["passed"] is False
    empty = client.post("/v1/learn/labs/L16/run", headers=HEADERS, json={"answers": {}})
    assert empty.status_code == 422
    assert "Answer at least one question" in empty.json()["detail"]
    unknown = client.post("/v1/learn/labs/L16/run", headers=HEADERS, json={"answers": {"Q9": "x"}})
    assert unknown.status_code == 422
    assert "Unknown question" in unknown.json()["detail"]
    bad_option = client.post("/v1/learn/labs/L16/run", headers=HEADERS, json={"answers": {"Q1": "nope"}})
    assert bad_option.status_code == 422
    assert "Unknown option" in bad_option.json()["detail"]
    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    case_events = [e for e in audit if e["event"] == "learn.lab.run" and e.get("kind") == "case-study"]
    assert len(case_events) == 5
    counters = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert counters["learn_labs_run"] == 5
    assert counters["learn_labs_passed"] == 2
    assert client.get("/v1/memory/audit/verify", headers=HEADERS).json()["valid"] is True


# --- Timed mock scenario -------------------------------------------------------


def test_timed_mock_starts_hides_answers_and_grades_with_score():
    client = make_client()
    started = client.post("/v1/learn/mock/start", headers=HEADERS)
    assert started.status_code == 200, started.text
    mock = started.json()
    assert mock["id"] == MOCK_SCENARIO["id"]
    assert mock["mock_id"].startswith("mock_")
    assert mock["title"] == "Tailwind Health timed mock"
    assert mock["minutes"] == 15 and mock["time_limit_seconds"] == 900
    assert mock["question_count"] == len(MOCK_SCENARIO["questions"]) == 6
    assert len(mock["questions"]) == 6
    assert mock["started_at"] and mock["expires_at"]
    assert "not an official" in mock["caveat"]
    for question in mock["questions"]:
        assert question["id"] and question["prompt"] and question["domain"] and len(question["options"]) == 4
        assert "answer" not in question and "explanation" not in question
    answers = {q["id"]: q["answer"] for q in MOCK_SCENARIO["questions"]}
    other = client.post(f"/v1/learn/mock/{mock['mock_id']}/submit", headers=OTHER, json={"answers": answers})
    assert other.status_code == 404
    first_wrong = dict(answers)
    q1 = MOCK_SCENARIO["questions"][0]
    first_wrong["Q1"] = next(o["id"] for o in q1["options"] if o["id"] != q1["answer"])
    result = client.post(f"/v1/learn/mock/{mock['mock_id']}/submit", headers=HEADERS, json={"answers": first_wrong})
    assert result.status_code == 200, result.text
    data = result.json()
    assert data["score"] == 83 and data["correct"] == 5 and data["total"] == 6 and data["answered"] == 6
    assert len(data["checks"]) == 6
    assert [c["ok"] for c in data["checks"]] == [False, True, True, True, True, True]
    assert data["checks"][0]["selected"] == first_wrong["Q1"]
    assert data["checks"][0]["expected"] == q1["answer"]
    assert data["checks"][0]["hint"]
    assert data["timed_out"] is False
    assert data["elapsed_seconds"] >= 0
    assert "5 of 6 correct (83%)" in data["feedback"]
    assert "not an official" in data["caveat"]
    duplicate = client.post(f"/v1/learn/mock/{mock['mock_id']}/submit", headers=HEADERS, json={"answers": answers})
    assert duplicate.status_code == 422
    assert "already submitted" in duplicate.json()["detail"]
    unknown = client.post("/v1/learn/mock/mock_missing/submit", headers=HEADERS, json={"answers": {}})
    assert unknown.status_code == 404
    # A validation error does not close the session.
    retry = client.post("/v1/learn/mock/start", headers=HEADERS).json()
    bad_option = client.post(f"/v1/learn/mock/{retry['mock_id']}/submit", headers=HEADERS, json={"answers": {"Q1": "nope"}})
    assert bad_option.status_code == 422
    assert "Unknown option" in bad_option.json()["detail"]
    bad_question = client.post(f"/v1/learn/mock/{retry['mock_id']}/submit", headers=HEADERS, json={"answers": {"Q9": "x"}})
    assert bad_question.status_code == 422
    assert "Unknown question" in bad_question.json()["detail"]
    perfect = client.post(f"/v1/learn/mock/{retry['mock_id']}/submit", headers=HEADERS, json={"answers": answers})
    assert perfect.status_code == 200
    perfect_data = perfect.json()
    assert perfect_data["score"] == 100 and perfect_data["correct"] == 6 and all(c["ok"] for c in perfect_data["checks"])
    empty_start = client.post("/v1/learn/mock/start", headers=HEADERS).json()
    blank = client.post(f"/v1/learn/mock/{empty_start['mock_id']}/submit", headers=HEADERS, json={})
    assert blank.status_code == 200
    assert blank.json()["score"] == 0 and blank.json()["answered"] == 0
    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    starts = [e for e in audit if e["event"] == "learn.mock.start"]
    submits = [e for e in audit if e["event"] == "learn.mock.submit"]
    assert len(starts) == 3 and len(submits) == 3
    wrong_event = next(e for e in submits if e["score"] == 83)
    assert wrong_event["correct"] == 5 and wrong_event["total"] == 6
    assert wrong_event["timed_out"] is False
    counters = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert counters["learn_mocks_started"] == 3 and counters["learn_mocks_submitted"] == 3
    assert client.get("/v1/memory/audit/verify", headers=HEADERS).json()["valid"] is True


def test_timed_mock_flags_a_late_submit(monkeypatch):
    clock = {"now": 1000.0}
    monkeypatch.setattr("app.learn._epoch", lambda: clock["now"])
    client = make_client()
    started = client.post("/v1/learn/mock/start", headers=HEADERS).json()
    clock["now"] = 1000.0 + 901.0
    answers = {q["id"]: q["answer"] for q in MOCK_SCENARIO["questions"]}
    response = client.post(f"/v1/learn/mock/{started['mock_id']}/submit", headers=HEADERS, json={"answers": answers})
    assert response.status_code == 200
    data = response.json()
    assert data["timed_out"] is True
    assert data["elapsed_seconds"] == 901
    assert data["time_limit_seconds"] == 900
    assert data["score"] == 100
    assert "time limit was reached" in data["feedback"]
    assert "timed out" in data["feedback"]
    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    submit_event = next(e for e in audit if e["event"] == "learn.mock.submit")
    assert submit_event["timed_out"] is True and submit_event["elapsed_seconds"] == 901


# --- Simulator ----------------------------------------------------------------


def test_startup_pilot_simulation_shows_findings_alternatives_cost_and_sales():
    client = make_client()
    response = client.post("/v1/learn/simulate", headers=HEADERS, json={})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["id"].startswith("sim_")
    assert data["scenario"]["id"] == "startup-pilot"
    assert [finding["id"] for finding in data["findings"]] == [
        "S01",
        "S02",
        "S03",
        "S04",
        "S07",
        "S08",
        "S10",
        "S11",
    ]
    assert sum(1 for finding in data["findings"] if finding["severity"] == "high") == 4
    for finding in data["findings"]:
        assert finding["why"] and finding["fix"] and finding["exam_domain"] and finding["doc"]
    assert len(data["alternatives"]) == 8
    assert all(alt["changes"] and alt["why"] for alt in data["alternatives"])
    assert data["setup"]["public_data_access"] is True
    rec = data["recommended_setup"]
    assert rec["public_data_access"] is False
    assert rec["private_network"] is True
    assert rec["gateway"] is True
    assert rec["region"] == "swedencentral"
    assert rec["purge_job"] is True
    assert rec["daily_turn_limit"] == 2000
    assert rec["max_items_per_user"] == 500
    assert rec["search"] is False
    assert rec["min_replicas"] == 0
    cost = data["cost"]
    assert cost["current_modeled_monthly"] == 145.0
    assert cost["recommended_modeled_monthly"] == 218.0
    assert cost["modeled_net_saving_usd"] == -73.0
    assert cost["modeled_net_saving_annual_usd"] == -876.0
    assert "not an azure quote" in cost["basis"].lower()
    assert "No live Azure price" in cost["not_verified"]
    assert len(cost["assumptions"]) >= len(cost["breakdown"])
    assert len(cost["breakdown"]) == 9
    assert any(row["item"] == "Warm Container Apps replicas" and row["current"] == 35.0 for row in cost["breakdown"])
    sales = data["sales"]
    assert "4 high severity" in sales["headline"]
    assert "modeled added cost $73.00/month" in sales["headline"]
    assert len(sales["talking_points"]) == 10
    assert "not a quote" in sales["disclaimer"].lower()
    assert "Design infrastructure solutions" in data["exam_links"]
    assert "not a quote" in data["caveat"].lower()

    audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    events = [event for event in audit if event["event"] == "learn.simulation.run"]
    assert len(events) == 1
    assert events[0]["scenario"] == "startup-pilot"
    assert events[0]["findings"] == 8 and events[0]["high"] == 4
    counters = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert counters["learn_simulations"] == 1
    assert client.get("/v1/memory/audit/verify", headers=HEADERS).json()["valid"] is True


def test_over_provisioned_scenario_shows_modeled_savings():
    client = make_client()
    data = client.post("/v1/learn/simulate", headers=HEADERS, json={"scenario": "over-provisioned"}).json()
    assert [finding["id"] for finding in data["findings"]] == ["S10", "S11", "S12"]
    assert all(finding["severity"] == "low" for finding in data["findings"])
    rec = data["recommended_setup"]
    assert rec["search"] is False
    assert rec["min_replicas"] == 0
    assert rec["storage_sku"] == "Standard_LRS"
    cost = data["cost"]
    assert cost["current_modeled_monthly"] == 373.0
    assert cost["recommended_modeled_monthly"] == 218.0
    assert cost["modeled_net_saving_usd"] == 155.0
    assert cost["modeled_net_saving_annual_usd"] == 1860.0
    assert "modeled net saving $155.00/month" in data["sales"]["headline"]
    assert "0 high severity" in data["sales"]["headline"]
    assert any("modeled net saving" in point for point in data["sales"]["talking_points"])


def test_clean_scenario_has_no_findings_and_zero_cost_change():
    client = make_client()
    data = client.post("/v1/learn/simulate", headers=HEADERS, json={"scenario": "eu-regulated"}).json()
    assert data["findings"] == []
    assert data["alternatives"] == []
    assert data["exam_links"] == []
    assert data["recommended_setup"] == data["setup"]
    assert data["cost"]["modeled_net_saving_usd"] == 0.0
    assert data["sales"]["headline"] == "No findings. The setup matches the local baseline rules."
    assert data["sales"]["talking_points"][-1] == "No exam domain is attached because there are no findings."
    assert "no modeled monthly cost change" in data["sales"]["talking_points"][-2]


def test_multi_region_scenario_adds_zone_and_region_controls():
    client = make_client()
    data = client.post("/v1/learn/simulate", headers=HEADERS, json={"scenario": "zone-and-region"}).json()
    assert [finding["id"] for finding in data["findings"]] == ["S05", "S06"]
    rec = data["recommended_setup"]
    assert rec["storage_sku"] == "Standard_GZRS"
    assert rec["second_region"] is True
    assert rec["front_door"] is True
    assert [alt["modeled_monthly_delta_usd"] for alt in data["alternatives"]] == [2.5, 102.5]
    assert data["cost"]["current_modeled_monthly"] == 293.0
    assert data["cost"]["recommended_modeled_monthly"] == 398.0
    assert data["cost"]["modeled_net_saving_usd"] == -105.0
    assert "modeled added cost $105.00/month" in data["sales"]["headline"]


def test_overrides_add_knowledge_search_and_remove_unneeded_region_costs():
    client = make_client()
    knowledge = client.post(
        "/v1/learn/simulate",
        headers=HEADERS,
        json={"scenario": "eu-regulated", "setup": {"search": False, "needs_knowledge": True}},
    ).json()
    assert [finding["id"] for finding in knowledge["findings"]] == ["S09"]
    assert knowledge["recommended_setup"]["search"] is True
    assert knowledge["cost"]["modeled_net_saving_usd"] == -75.0

    region = client.post(
        "/v1/learn/simulate",
        headers=HEADERS,
        json={"scenario": "eu-regulated", "setup": {"second_region": True, "front_door": True}},
    ).json()
    assert [finding["id"] for finding in region["findings"]] == ["S13"]
    rec = region["recommended_setup"]
    assert rec["second_region"] is False and rec["front_door"] is False
    assert region["cost"]["current_modeled_monthly"] == 390.5
    assert region["cost"]["modeled_net_saving_usd"] == 95.0


def test_setup_overrides_are_coerced_and_unknown_values_fall_back():
    client = make_client()
    data = client.post(
        "/v1/learn/simulate",
        headers=HEADERS,
        json={
            "scenario": "eu-regulated",
            "setup": {
                "residency": "",
                "region": " Sweden Central!! ",
                "public_data_access": "false",
                "gateway": 1,
                "private_network": None,
                "storage_sku": "standard_zrs",
                "min_replicas": -3,
                "max_items_per_user": True,
                "search": "no",
                "users": "lots",
                "daily_turn_limit": None,
                "unknown_field": "ignored",
            },
        },
    ).json()
    setup = data["setup"]
    assert setup["residency"] == ""
    assert setup["region"] == "swedencentral"
    assert setup["public_data_access"] is False
    assert setup["gateway"] is True
    assert setup["private_network"] is True
    assert setup["storage_sku"] == "Standard_ZRS"
    assert setup["min_replicas"] == 0
    assert setup["max_items_per_user"] == 500
    assert setup["search"] is False
    assert setup["users"] == 500
    assert setup["daily_turn_limit"] == 2000
    assert "unknown_field" not in setup

    fallback = client.post(
        "/v1/learn/simulate",
        headers=HEADERS,
        json={
            "scenario": "over-provisioned",
            "setup": {"region": None, "residency": 7, "storage_sku": ["nope"], "min_replicas": "bad", "daily_turn_limit": "bad"},
        },
    ).json()
    assert fallback["setup"]["region"] == "eastus2"
    assert fallback["setup"]["residency"] == "US"
    assert fallback["setup"]["storage_sku"] == "Standard_GZRS"
    assert fallback["setup"]["min_replicas"] == 2
    assert fallback["setup"]["daily_turn_limit"] == 1000
    assert [finding["id"] for finding in fallback["findings"]] == ["S10", "S11", "S12"]


def test_simulation_input_validation_and_user_isolation():
    client = make_client()
    client.post("/v1/learn/simulate", headers=OTHER, json={"scenario": "startup-pilot"})
    other_audit = client.get("/v1/memory/audit", headers=OTHER).json()
    assert any(event["event"] == "learn.simulation.run" for event in other_audit)
    first_audit = client.get("/v1/memory/audit", headers=HEADERS).json()
    assert not any(event["event"] == "learn.simulation.run" for event in first_audit)
    first_counters = client.get("/v1/usage", headers=HEADERS).json()["counters"]
    assert first_counters.get("learn_simulations", 0) == 0
    assert client.post("/v1/learn/simulate", json={}).status_code == 422
    assert client.post("/v1/learn/simulate", headers=HEADERS, json={"setup": "nope"}).status_code == 422
    assert client.post("/v1/learn/simulate", headers=HEADERS, json={"scenario": "x" * 41}).status_code == 422
