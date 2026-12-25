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
        )
