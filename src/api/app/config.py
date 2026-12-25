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
    """

    store: str = "memory"
    cosmos_endpoint: str = ""
    cosmos_database: str = "ecosphere"
    cosmos_container: str = "memory"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            store=os.getenv("ECOSPHERE_STORE", "memory").strip().lower(),
            cosmos_endpoint=os.getenv("ECOSPHERE_COSMOS_ENDPOINT", "").strip(),
            cosmos_database=os.getenv("ECOSPHERE_COSMOS_DATABASE", "ecosphere").strip(),
            cosmos_container=os.getenv("ECOSPHERE_COSMOS_CONTAINER", "memory").strip(),
        )
