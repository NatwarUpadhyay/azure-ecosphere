"""HTTP tests for the Ecosphere memory API and console."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from app.service import MemoryService
from app.store import InMemoryStore

HEADERS = {"X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482"}


def make_client() -> TestClient:
    return TestClient(create_app(service=MemoryService(InMemoryStore())))


def test_healthz():
    body = make_client().get("/healthz").json()
    assert body["status"] == "ok"
    assert body["service"] == "ecosphere-memory-api"


def test_missing_identity_headers_are_rejected():
    client = make_client()
    response = client.post("/v1/memory/remember", json={"type": "profile", "content": "x"})
    assert response.status_code == 422


def test_remember_recall_forget_roundtrip():
    client = make_client()

    created = client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "profile", "key": "currency", "content": "User prefers EUR currency."},
    )
    assert created.status_code == 201
    item = created.json()
    assert item["key"] == "currency"
    assert item["status"] == "active"

    hits = client.post(
        "/v1/memory/recall", headers=HEADERS, json={"query": "Which currency?"}
    ).json()["hits"]
    assert hits
    assert hits[0]["item"]["key"] == "currency"

    listed = client.get("/v1/memory/items", headers=HEADERS).json()
    assert len(listed) == 1

    deleted = client.post(
        "/v1/memory/forget", headers=HEADERS, json={"key": "currency"}
    ).json()
    assert deleted == {"deleted": 1}

    after = client.post(
        "/v1/memory/recall", headers=HEADERS, json={"query": "currency"}
    ).json()["hits"]
    assert after == []


def test_sensitive_content_returns_422():
    client = make_client()
    response = client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "profile", "content": "api_key=abc123"},
    )
    assert response.status_code == 422
    assert "sensitive" in response.json()["detail"]


def test_consolidate_endpoint():
    client = make_client()
    client.post(
        "/v1/memory/remember",
        headers=HEADERS,
        json={"type": "episode", "key": "promo", "content": "code", "ttl_days": 1},
    )
    stats = client.post("/v1/memory/consolidate", headers=HEADERS).json()
    assert stats == {"expired": 0, "merged": 0, "remaining": 1}


def test_console_is_served():
    response = make_client().get("/")
    assert response.status_code == 200
    assert "Ecosphere" in response.text


def test_console_sends_security_headers():
    response = make_client().get("/")
    csp = response.headers["content-security-policy"]
    assert "script-src 'self'" in csp
    assert "object-src 'none'" in csp
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-cache"


def test_api_sends_hardening_headers_without_console_csp():
    response = make_client().get("/healthz")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "content-security-policy" not in response.headers
