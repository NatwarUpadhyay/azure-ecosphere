"""Embeddings for semantic recall: deterministic local fallback plus Foundry.

Two embedders share one protocol:

- ``deterministic_embedding`` hashes tokens and character trigrams into a fixed
  vector. It needs no model, no network, and no cost, so local mode and tests
  get a real cosine similarity signal offline.
- ``FoundryEmbeddingClient`` calls a Microsoft Foundry embedding deployment
  (for example ``text-embedding-3-small``) with managed identity. The vector
  goes into ``content_vector``, which the Cosmos DB vector index covers.

If the model call fails, the remember step keeps the item and leaves
``content_vector`` empty. Recall still works with keyword scoring.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Callable, Protocol

from .config import Settings

EMBEDDING_DIMENSIONS = 1536
_WORD_RE = re.compile(r"[a-z0-9]+")

HttpPost = Callable[[str, dict[str, str], dict[str, Any]], dict[str, Any]]


class EmbeddingError(RuntimeError):
    """Raised when the embedding model is not configured or the call fails."""


class EmbeddingModel(Protocol):
    """What the memory service needs from an embedder: text in, vector out."""

    deployment: str
    dimensions: int

    def embed(self, text: str) -> list[float]: ...


def deterministic_embedding(text: str, dimensions: int = EMBEDDING_DIMENSIONS) -> list[float]:
    """Hash tokens and trigrams into a unit vector. Stable across processes."""
    vector = [0.0] * dimensions
    words = [w for w in _WORD_RE.findall((text or "").lower()) if len(w) > 1]
    features = list(words) + [f"{a} {b}" for a, b in zip(words, words[1:])]
    for word in words:
        features.extend(word[i : i + 3] for i in range(max(0, len(word) - 2)))
    for feature in features:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        index = int.from_bytes(digest[:4], "big") % dimensions
        sign = 1.0 if digest[4] & 1 else -1.0
        vector[index] += sign
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0.0:
        return vector
    return [value / norm for value in vector]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity in [-1, 1]. Returns 0 for empty or mismatched vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))


class FoundryEmbeddingClient:
    """Minimal Microsoft Foundry (Azure OpenAI) embeddings client."""

    def __init__(
        self,
        endpoint: str,
        deployment: str,
        *,
        dimensions: int = EMBEDDING_DIMENSIONS,
        api_version: str = "2024-10-21",
        api_key: str = "",
        token_scope: str = "https://ai.azure.com/.default",
        credential: Any | None = None,
        http_post: HttpPost | None = None,
        timeout: float = 20.0,
    ) -> None:
        if not endpoint:
            raise EmbeddingError("ECOSPHERE_FOUNDRY_ENDPOINT is required for embeddings")
        self.endpoint = endpoint.rstrip("/")
        self.deployment = deployment
        self.dimensions = dimensions
        self.api_version = api_version
        self.token_scope = token_scope
        self._api_key = api_key
        self._credential = credential
        self._http_post = http_post
        self._timeout = timeout

    @property
    def url(self) -> str:
        return (
            f"{self.endpoint}/openai/deployments/{self.deployment}"
            f"/embeddings?api-version={self.api_version}"
        )

    def _entra_token(self) -> str:
        if self._credential is None:
            try:
                from azure.identity import DefaultAzureCredential
            except ImportError as exc:  # pragma: no cover - optional package
                raise EmbeddingError(
                    "No embedding credential: set ECOSPHERE_FOUNDRY_API_KEY or install "
                    "requirements-azure.txt for managed identity."
                ) from exc
            self._credential = DefaultAzureCredential()
        try:
            return self._credential.get_token(self.token_scope).token
        except Exception as exc:
            raise EmbeddingError(f"Could not get an Entra ID token: {exc}") from exc

    def _post(self, url: str, headers: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
        if self._http_post is not None:
            return self._http_post(url, headers, payload)
        import httpx

        try:
            response = httpx.post(url, headers=headers, json=payload, timeout=self._timeout)
        except httpx.HTTPError as exc:
            raise EmbeddingError(f"Embedding call failed: {exc}") from exc
        if response.status_code >= 400:
            raise EmbeddingError(f"Embedding endpoint returned HTTP {response.status_code}")
        return response.json()

    def embed(self, text: str) -> list[float]:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["api-key"] = self._api_key
        else:
            headers["Authorization"] = f"Bearer {self._entra_token()}"
        data = self._post(self.url, headers, {"input": text})
        try:
            vector = data["data"][0]["embedding"]
        except (KeyError, IndexError, TypeError) as exc:
            raise EmbeddingError("Embedding response had no vector") from exc
        if not isinstance(vector, list) or not vector:
            raise EmbeddingError("Embedding response had an empty vector")
        return [float(value) for value in vector]


def build_embedding_client(settings: Settings) -> FoundryEmbeddingClient | None:
    """Return a Foundry embedding client when configured, else None (local only)."""
    mode = (settings.embedding_mode or "auto").strip().lower()
    if mode == "off":
        return None
    if mode not in ("auto", "model"):
        raise ValueError(f"Unknown ECOSPHERE_EMBEDDING_MODE value: {settings.embedding_mode}")
    if not settings.foundry_endpoint:
        return None
    return FoundryEmbeddingClient(
        settings.foundry_endpoint,
        settings.foundry_embedding_deployment,
        dimensions=settings.embedding_dimensions,
        api_version=settings.foundry_api_version,
        api_key=settings.foundry_api_key,
        token_scope=settings.foundry_token_scope,
    )
