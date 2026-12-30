"""Runtime settings, read from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Settings for the memory API.

    - ECOSPHERE_STORE: "memory" (local, ephemeral) or "cosmos" (Azure Cosmos DB).
    - ECOSPHERE_COSMOS_ENDPOINT: Cosmos DB account endpoint, for example
      https://ecosphere-xxxx.documents.azure.com:443/
    - ECOSPHERE_COSMOS_DATABASE: database name. Default "ecosphere".
    - ECOSPHERE_COSMOS_CONTAINER: container name. Default "memory".
    - ECOSPHERE_ANSWER_MODE: "auto" (default), "model", or "deterministic".
      auto uses the Foundry model when ECOSPHERE_FOUNDRY_ENDPOINT is set.
    - ECOSPHERE_FOUNDRY_ENDPOINT: Microsoft Foundry endpoint for model answers.
    - ECOSPHERE_FOUNDRY_DEPLOYMENT: chat model deployment name. Default "gpt-4o-mini".
    - ECOSPHERE_FOUNDRY_API_VERSION: chat completions API version.
    - ECOSPHERE_FOUNDRY_API_KEY: optional key for local testing. Empty means
      managed identity (DefaultAzureCredential).
    - ECOSPHERE_FOUNDRY_TOKEN_SCOPE: Entra ID token scope for the model call.
    - ECOSPHERE_DAILY_TURN_LIMIT: max /v1/memory/turn calls per tenant per UTC
      day. 0 (default) means no limit.
    - ECOSPHERE_MAX_ITEMS_PER_USER: max active memory items per user. 0
      (default) means no limit.
    - ECOSPHERE_EMBEDDING_MODE: "auto" (default; use the Foundry embedding
      deployment when ECOSPHERE_FOUNDRY_ENDPOINT is set), "model", or "off".
      Without an endpoint, recall uses the deterministic local embedder.
    - ECOSPHERE_FOUNDRY_EMBEDDING_DEPLOYMENT: embedding deployment name.
      Default "text-embedding-3-small" (1536 dimensions).
    - ECOSPHERE_EMBEDDING_DIMENSIONS: vector length. Default 1536, matching
      the Cosmos DB vector index policy.
    - ECOSPHERE_KNOWLEDGE_ENDPOINT: Azure AI Search endpoint for knowledge
      retrieval. Empty means the knowledge tool is off.
    - ECOSPHERE_KNOWLEDGE_INDEX: search index name. Default "ecosphere-policies".
    - ECOSPHERE_KNOWLEDGE_API_KEY: optional key for local testing. Empty means
      managed identity.
    - ECOSPHERE_KNOWLEDGE_API_VERSION: search API version.
    - ECOSPHERE_KNOWLEDGE_TOKEN_SCOPE: Entra ID scope for the search call.
    - ECOSPHERE_ADMIN_TOKEN: shared secret for POST /v1/admin/purge. Empty
      means the admin purge endpoint is disabled (503).
    - ECOSPHERE_PURGE_RETENTION_DAYS: default retention window for hard purge
      of deleted, superseded, and expired items. Default 30.
    - ECOSPHERE_CHECKPOINT_DIR: directory for agent run checkpoints (one JSON
      file per run). Empty means in-memory checkpoints (default local mode);
      a directory keeps checkpoints across API restarts.
    - ECOSPHERE_OTEL_ENDPOINT: optional OTLP/HTTP base URL. When set,
      POST /v1/observability/export sends JSON to <endpoint>/v1/traces.
    - ECOSPHERE_OTEL_SERVICE_NAME: service.name resource attribute. Default
      "ecosphere".
    - ECOSPHERE_PUBLIC_URL: public base URL used in the A2A agent card.
      Default "http://127.0.0.1:8000".
    - ECOSPHERE_AGENT_TOKEN_SECRET: optional HMAC secret for local agent
      tokens. Empty means a random secret per process.
    - ECOSPHERE_AGENT_TOKEN_TTL_SECONDS: default local agent token lifetime.
      Default 900, clamped to 1-3600.
    - ECOSPHERE_ENTRA_TENANT_ID and ECOSPHERE_ENTRA_BLUEPRINT_APP_ID: optional
      labels in the agent identity manifest. No Microsoft Graph call is made.
    """

    store: str = "memory"
    cosmos_endpoint: str = ""
    cosmos_database: str = "ecosphere"
    cosmos_container: str = "memory"
    answer_mode: str = "auto"
    foundry_endpoint: str = ""
    foundry_deployment: str = "gpt-4o-mini"
    foundry_api_version: str = "2024-10-21"
    foundry_api_key: str = ""
    foundry_token_scope: str = "https://ai.azure.com/.default"
    daily_turn_limit: int = 0
    max_items_per_user: int = 0
    embedding_mode: str = "auto"
    foundry_embedding_deployment: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    knowledge_endpoint: str = ""
    knowledge_index: str = "ecosphere-policies"
    knowledge_api_key: str = ""
    knowledge_api_version: str = "2024-07-01"
    knowledge_token_scope: str = "https://search.azure.com/.default"
    admin_token: str = ""
    purge_retention_days: int = 30
    checkpoint_dir: str = ""
    otel_endpoint: str = ""
    otel_service_name: str = "ecosphere"
    public_url: str = "http://127.0.0.1:8000"
    agent_token_secret: str = ""
    agent_token_ttl_seconds: int = 900
    entra_tenant_id: str = ""
    entra_blueprint_app_id: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            store=os.getenv("ECOSPHERE_STORE", "memory").strip().lower(),
            cosmos_endpoint=os.getenv("ECOSPHERE_COSMOS_ENDPOINT", "").strip(),
            cosmos_database=os.getenv("ECOSPHERE_COSMOS_DATABASE", "ecosphere").strip(),
            cosmos_container=os.getenv("ECOSPHERE_COSMOS_CONTAINER", "memory").strip(),
            answer_mode=os.getenv("ECOSPHERE_ANSWER_MODE", "auto").strip().lower(),
            foundry_endpoint=os.getenv("ECOSPHERE_FOUNDRY_ENDPOINT", "").strip(),
            foundry_deployment=os.getenv("ECOSPHERE_FOUNDRY_DEPLOYMENT", "gpt-4o-mini").strip(),
            foundry_api_version=os.getenv("ECOSPHERE_FOUNDRY_API_VERSION", "2024-10-21").strip(),
            foundry_api_key=os.getenv("ECOSPHERE_FOUNDRY_API_KEY", "").strip(),
            foundry_token_scope=os.getenv(
                "ECOSPHERE_FOUNDRY_TOKEN_SCOPE", "https://ai.azure.com/.default"
            ).strip(),
            daily_turn_limit=_int_env("ECOSPHERE_DAILY_TURN_LIMIT", 0),
            max_items_per_user=_int_env("ECOSPHERE_MAX_ITEMS_PER_USER", 0),
            embedding_mode=os.getenv("ECOSPHERE_EMBEDDING_MODE", "auto").strip().lower(),
            foundry_embedding_deployment=os.getenv(
                "ECOSPHERE_FOUNDRY_EMBEDDING_DEPLOYMENT", "text-embedding-3-small"
            ).strip(),
            embedding_dimensions=max(1, _int_env("ECOSPHERE_EMBEDDING_DIMENSIONS", 1536)),
            knowledge_endpoint=os.getenv("ECOSPHERE_KNOWLEDGE_ENDPOINT", "").strip(),
            knowledge_index=os.getenv("ECOSPHERE_KNOWLEDGE_INDEX", "ecosphere-policies").strip(),
            knowledge_api_key=os.getenv("ECOSPHERE_KNOWLEDGE_API_KEY", "").strip(),
            knowledge_api_version=os.getenv(
                "ECOSPHERE_KNOWLEDGE_API_VERSION", "2024-07-01"
            ).strip(),
            knowledge_token_scope=os.getenv(
                "ECOSPHERE_KNOWLEDGE_TOKEN_SCOPE", "https://search.azure.com/.default"
            ).strip(),
            admin_token=os.getenv("ECOSPHERE_ADMIN_TOKEN", "").strip(),
            purge_retention_days=_int_env("ECOSPHERE_PURGE_RETENTION_DAYS", 30),
            checkpoint_dir=os.getenv("ECOSPHERE_CHECKPOINT_DIR", "").strip(),
            otel_endpoint=os.getenv("ECOSPHERE_OTEL_ENDPOINT", "").strip(),
            otel_service_name=os.getenv("ECOSPHERE_OTEL_SERVICE_NAME", "ecosphere").strip() or "ecosphere",
            public_url=os.getenv("ECOSPHERE_PUBLIC_URL", "http://127.0.0.1:8000").strip().rstrip("/") or "http://127.0.0.1:8000",
            agent_token_secret=os.getenv("ECOSPHERE_AGENT_TOKEN_SECRET", "").strip(),
            agent_token_ttl_seconds=min(3600, max(1, _int_env("ECOSPHERE_AGENT_TOKEN_TTL_SECONDS", 900))),
            entra_tenant_id=os.getenv("ECOSPHERE_ENTRA_TENANT_ID", "").strip(),
            entra_blueprint_app_id=os.getenv("ECOSPHERE_ENTRA_BLUEPRINT_APP_ID", "").strip(),
        )


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return max(0, int(raw))
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
