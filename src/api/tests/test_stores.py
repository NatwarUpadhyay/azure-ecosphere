"""Tests for the Cosmos DB adapter, telemetry/metrics, limits, and settings parsing."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from types import ModuleType, SimpleNamespace

import pytest

from app.config import Settings
from app.models import MemoryItem, MemoryStatus, MemoryType
from app.store_cosmos import CosmosMemoryStore
from app.telemetry import COUNTERS, Limits, Telemetry
from conftest import FakeClock


def make_item(**overrides) -> MemoryItem:
    now = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)
    data = dict(
        id="mem_1",
        tenant_id="contoso",
        user_id="u_482",
        type=MemoryType.profile,
        key="currency",
        content="User prefers EUR currency.",
        entities=["currency"],
        confidence=0.9,
        status=MemoryStatus.active,
        created_at=now,
        updated_at=now,
        expires_at=now + timedelta(days=180),
    )
    data.update(overrides)
    return MemoryItem(**data)


class FakeContainer:
    """In-memory stand-in for a Cosmos DB container client."""

    def __init__(self, rows: list[dict] | None = None) -> None:
        self.items: dict[str, dict] = {row.get("id", ""): row for row in (rows or [])}
        self.calls: list[tuple[str, dict]] = []

    def upsert_item(self, body: dict) -> None:
        self.calls.append(("upsert", body))
        self.items[body["id"]] = body

    def read_item(self, item: str, partition_key: str) -> dict:
        self.calls.append(("read", {"item": item, "partition_key": partition_key}))
        if item not in self.items:
            raise KeyError(item)
        return self.items[item]

    def delete_item(self, item: str, partition_key: str) -> None:
        self.calls.append(("delete", {"item": item, "partition_key": partition_key}))
        if item not in self.items:
            raise KeyError(item)
        del self.items[item]

    def query_items(self, **kwargs):
        self.calls.append(("query", kwargs))
        rows = list(self.items.values())
        params = {p["name"]: p["value"] for p in kwargs.get("parameters", [])}
        if "@tenant" in params:
            rows = [row for row in rows if row["tenant_id"] == params["@tenant"]]
        if "@user" in params:
            rows = [row for row in rows if row["user_id"] == params["@user"]]
        return rows


def make_store(container: FakeContainer) -> CosmosMemoryStore:
    store = object.__new__(CosmosMemoryStore)
    store._container = container  # type: ignore[attr-defined]
    return store


# --- Cosmos adapter ---------------------------------------------------------


def test_cosmos_roundtrip_put_get_delete():
    container = FakeContainer()
    store = make_store(container)
    item = make_item()

    store.put(item)
    stored = store.get("contoso", item.id)
    assert stored is not None
    assert stored.id == item.id
    assert stored.content == item.content
    assert stored.type == MemoryType.profile
    assert stored.expires_at == item.expires_at

    store.delete("contoso", item.id)
    assert store.get("contoso", item.id) is None
    # Deleting an item that is already gone stays quiet (purge is idempotent).
    store.delete("contoso", item.id)
    assert [name for name, _ in container.calls] == ["upsert", "read", "delete", "read", "delete"]


def test_cosmos_read_missing_item_returns_none():
    store = make_store(FakeContainer())
    assert store.get("contoso", "mem_missing") is None


def test_cosmos_list_for_user_queries_by_tenant_partition():
    container = FakeContainer(
        [
            make_item(id="mem_1").model_dump(mode="json"),
            make_item(id="mem_2", user_id="u_999").model_dump(mode="json"),
            make_item(id="mem_3", tenant_id="fabrikam").model_dump(mode="json"),
        ]
    )
    store = make_store(container)

    items = store.list_for_user("contoso", "u_482")

    assert [item.id for item in items] == ["mem_1"]
    name, call = container.calls[-1]
    assert name == "query"
    assert call["partition_key"] == "contoso"
    assert "c.user_id = @user" in call["query"]
    params = {p["name"]: p["value"] for p in call["parameters"]}
    assert params == {"@tenant": "contoso", "@user": "u_482"}


def test_cosmos_list_all_supports_cross_partition_and_tenant_filter():
    rows = [
        make_item(id="mem_1").model_dump(mode="json"),
        make_item(id="mem_2", tenant_id="fabrikam").model_dump(mode="json"),
    ]
    container = FakeContainer(rows)
    store = make_store(container)

    everything = store.list_all()
    assert {item.id for item in everything} == {"mem_1", "mem_2"}
    name, call = container.calls[-1]
    assert name == "query"
    assert call["enable_cross_partition_query"] is True
    assert "parameters" not in call

    contoso = store.list_all("contoso")
    assert [item.id for item in contoso] == ["mem_1"]
    name, call = container.calls[-1]
    assert call["partition_key"] == "contoso"
    assert "parameters" in call and "enable_cross_partition_query" not in call


def test_cosmos_search_vector_returns_items_and_clamps_limit():
    container = FakeContainer([make_item(id="mem_1", content_vector=[1.0, 0.0]).model_dump(mode="json")])
    store = make_store(container)

    rows = store.search_vector("contoso", "u_482", [1.0, 0.0], limit=0)

    assert [item.id for item in rows] == ["mem_1"]
    name, call = container.calls[-1]
    assert name == "query"
    assert "SELECT TOP 1 *" in call["query"]
    assert "ORDER BY VectorDistance(c.content_vector, @vector)" in call["query"]
    assert call["partition_key"] == "contoso"


def test_cosmos_store_constructor_builds_client_from_sdk(monkeypatch):
    created: dict = {}

    class FakeCosmosClient:
        def __init__(self, endpoint, credential=None):
            created["endpoint"] = endpoint
            created["credential"] = credential

        def get_database_client(self, database):
            created["database"] = database
            return SimpleNamespace(
                get_container_client=lambda container: created.setdefault("container", container)
            )

    class FakeDefaultCredential:
        def __init__(self):
            created["default_credential"] = True

    azure = ModuleType("azure")
    cosmos = ModuleType("azure.cosmos")
    cosmos.CosmosClient = FakeCosmosClient
    identity = ModuleType("azure.identity")
    identity.DefaultAzureCredential = FakeDefaultCredential
    for name, module in {
        "azure": azure,
        "azure.cosmos": cosmos,
        "azure.identity": identity,
    }.items():
        monkeypatch.setitem(sys.modules, name, module)

    store = CosmosMemoryStore("https://example.documents.azure.com:443/", "ecosphere", "memory")

    assert isinstance(store, CosmosMemoryStore)
    assert created["endpoint"] == "https://example.documents.azure.com:443/"
    assert created["database"] == "ecosphere"
    assert created["container"] == "memory"
    assert created["default_credential"] is True

    # A passed credential is used instead of DefaultAzureCredential.
    credential = object()
    created.clear()
    CosmosMemoryStore("https://example.documents.azure.com:443/", "ecosphere", "memory", credential)
    assert created["credential"] is credential
    assert "default_credential" not in created


def test_cosmos_store_constructor_requires_endpoint():
    with pytest.raises(ValueError, match="ECOSPHERE_COSMOS_ENDPOINT"):
        CosmosMemoryStore("", "ecosphere", "memory")


# --- telemetry and limits ---------------------------------------------------


def test_telemetry_counts_by_scope_and_snapshot():
    clock = FakeClock()
    telemetry = Telemetry(clock=clock, limits=Limits(daily_turn_limit=5, max_items_per_user=3))

    telemetry.count("remembers", tenant_id="contoso", user_id="u_482", n=2)
    telemetry.count("remembers", tenant_id="contoso", user_id="u_999")
    telemetry.count("remembers", tenant_id="fabrikam")
    telemetry.count("turns")

    user = telemetry.snapshot("contoso", "u_482")
    tenant = telemetry.snapshot("contoso")
    everything = telemetry.snapshot()
    assert user["remembers"] == 2
    assert tenant["remembers"] == 3
    assert everything["remembers"] == 4
    assert everything["turns"] == 1
    assert set(everything) == set(COUNTERS)
    # Counters without a tenant stay in the process totals only.
    assert tenant["turns"] == 0
    # Unknown tenant and user scopes return zero counters, not an error.
    assert telemetry.snapshot("nobody", "nobody")["remembers"] == 0
    assert telemetry.snapshot("nobody")["turns"] == 0


def test_telemetry_turns_today_resets_at_midnight_and_quota_flag(clock):
    telemetry = Telemetry(clock=clock, limits=Limits(daily_turn_limit=2))

    telemetry.record_turn(tenant_id="contoso", user_id="u_482")
    assert not telemetry.quota_exceeded("contoso")
    telemetry.record_turn(tenant_id="contoso")
    assert telemetry.turns_today("contoso") == 2
    assert telemetry.quota_exceeded("contoso")
    assert not telemetry.quota_exceeded("fabrikam")

    clock.advance(days=1)
    assert telemetry.turns_today("contoso") == 0
    assert not telemetry.quota_exceeded("contoso")

    unlimited = Telemetry(clock=clock, limits=Limits())
    for _ in range(10):
        unlimited.record_turn(tenant_id="contoso")
    assert not unlimited.quota_exceeded("contoso")


def test_telemetry_prometheus_escapes_labels_and_reports_gauges(clock):
    telemetry = Telemetry(clock=clock, limits=Limits(daily_turn_limit=7))
    telemetry.count("remembers", tenant_id='we"ird\\tenant\nname')
    telemetry.record_turn(tenant_id="contoso")
    clock.advance(seconds=90)

    text = telemetry.prometheus()

    assert "# TYPE ecosphere_turns_total counter" in text
    assert "ecosphere_turns_total 1" in text
    assert 'ecosphere_turns_today{tenant="contoso"} 1' in text
    assert "ecosphere_daily_turn_limit 7" in text
    assert 'ecosphere_tenant_remembers_total{tenant="we\\"ird\\\\tenant name"} 1' in text
    assert "ecosphere_uptime_seconds 90" in text
    assert text.endswith("\n")


def test_limits_from_env_and_telemetry_defaults():
    assert Limits.from_env() == Limits(daily_turn_limit=0, max_items_per_user=0)
    assert Telemetry().limits == Limits()


def test_limits_from_env_reads_values(monkeypatch):
    monkeypatch.setenv("ECOSPHERE_DAILY_TURN_LIMIT", "1500")
    monkeypatch.setenv("ECOSPHERE_MAX_ITEMS_PER_USER", "50")
    assert Limits.from_env() == Limits(daily_turn_limit=1500, max_items_per_user=50)
    telemetry = Telemetry.from_env() if hasattr(Telemetry, "from_env") else None
    assert telemetry is None or telemetry.limits.max_items_per_user == 50


def test_limits_from_env_rejects_non_integer(monkeypatch):
    monkeypatch.setenv("ECOSPHERE_DAILY_TURN_LIMIT", "many")
    with pytest.raises(ValueError, match="ECOSPHERE_DAILY_TURN_LIMIT"):
        Limits.from_env()


def test_settings_from_env_rejects_non_integer_and_reads_defaults(monkeypatch):
    monkeypatch.setenv("ECOSPHERE_MAX_ITEMS_PER_USER", "lots")
    with pytest.raises(ValueError, match="ECOSPHERE_MAX_ITEMS_PER_USER"):
        Settings.from_env()

    monkeypatch.setenv("ECOSPHERE_MAX_ITEMS_PER_USER", "12")
    settings = Settings.from_env()
    assert settings.max_items_per_user == 12
    assert settings.daily_turn_limit == 0
    assert settings.store == "memory"
    assert settings.knowledge_index == "ecosphere-policies"
