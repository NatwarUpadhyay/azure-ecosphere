"""Enterprise knowledge retrieval over Azure AI Search (the Foundry IQ base).

The memory layer tells the agent who the user is. This module tells the agent
what the company knows. It queries one Azure AI Search index with managed
identity and returns short passages with citations (title, content, score).

The index is the same search service that Foundry IQ knowledge bases use.
Create the index and load your policy documents, then set:

    ECOSPHERE_KNOWLEDGE_ENDPOINT=https://<your-search>.search.windows.net
    ECOSPHERE_KNOWLEDGE_INDEX=ecosphere-policies

When the endpoint is empty, the knowledge tool is off and the API returns 503.
"""

from __future__ import annotations

from typing import Any, Callable, Protocol

from .config import Settings

HttpPost = Callable[[str, dict[str, str], dict[str, Any]], dict[str, Any]]

_TEXT_FIELDS = ("content", "chunk", "text", "snippet", "description", "body")
_TITLE_FIELDS = ("title", "name", "file_name", "source", "heading")
_URL_FIELDS = ("url", "source_url", "metadata_storage_path", "link")
_METADATA_FIELDS = frozenset({"id", "key", "@search.score", "@search.highlights"}) | frozenset(
    _TITLE_FIELDS
) | frozenset(_URL_FIELDS)


class KnowledgeError(RuntimeError):
    """Raised when the knowledge service is not configured or the call fails."""


class KnowledgeClient(Protocol):
    """What the harness needs from a knowledge store."""

    def search(self, query: str, top: int = 3) -> list[dict[str, Any]]: ...


class SearchKnowledgeClient:
    """Azure AI Search retrieval client with Entra ID auth."""

    def __init__(
        self,
        endpoint: str,
        index: str,
        *,
        api_version: str = "2024-07-01",
        api_key: str = "",
        token_scope: str = "https://search.azure.com/.default",
        credential: Any | None = None,
        http_post: HttpPost | None = None,
        timeout: float = 15.0,
    ) -> None:
        if not endpoint:
            raise KnowledgeError("ECOSPHERE_KNOWLEDGE_ENDPOINT is required")
        if not index:
            raise KnowledgeError("ECOSPHERE_KNOWLEDGE_INDEX is required")
        self.endpoint = endpoint.rstrip("/")
        self.index = index
        self.api_version = api_version
        self.token_scope = token_scope
        self._api_key = api_key
        self._credential = credential
        self._http_post = http_post
        self._timeout = timeout

    @property
    def url(self) -> str:
        return f"{self.endpoint}/indexes('{self.index}')/docs/search?api-version={self.api_version}"

    def _entra_token(self) -> str:
        if self._credential is None:
            try:
                from azure.identity import DefaultAzureCredential
            except ImportError as exc:  # pragma: no cover - optional package
                raise KnowledgeError(
                    "No search credential: set ECOSPHERE_KNOWLEDGE_API_KEY or install "
                    "requirements-azure.txt for managed identity."
                ) from exc
            self._credential = DefaultAzureCredential()
        try:
            return self._credential.get_token(self.token_scope).token
        except Exception as exc:
            raise KnowledgeError(f"Could not get an Entra ID token: {exc}") from exc

    def _post(self, url: str, headers: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
        if self._http_post is not None:
            return self._http_post(url, headers, payload)
        import httpx

        try:
            response = httpx.post(url, headers=headers, json=payload, timeout=self._timeout)
        except httpx.HTTPError as exc:
            raise KnowledgeError(f"Knowledge search failed: {exc}") from exc
        if response.status_code >= 400:
            raise KnowledgeError(f"Knowledge search returned HTTP {response.status_code}")
        return response.json()

    def search(self, query: str, top: int = 3) -> list[dict[str, Any]]:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["api-key"] = self._api_key
        else:
            headers["Authorization"] = f"Bearer {self._entra_token()}"
        data = self._post(self.url, headers, {"search": query, "top": top})
        rows = data.get("value") or []
        hits: list[dict[str, Any]] = []
        for position, row in enumerate(rows):
            if not isinstance(row, dict):
                continue
            source_id = str(row.get("id") or row.get("key") or f"doc-{position + 1}")
            title = _first_text(row, _TITLE_FIELDS) or source_id
            content = _first_text(row, _TEXT_FIELDS) or _remaining_text(row)
            if not content:
                continue
            score = row.get("@search.score")
            hits.append(
                {
                    "id": source_id,
                    "title": title,
                    "content": content[:1200],
                    "url": _first_text(row, _URL_FIELDS) or None,
                    "score": round(float(score), 4) if isinstance(score, (int, float)) else None,
                }
            )
        return hits


def _first_text(row: dict[str, Any], fields: tuple[str, ...]) -> str:
    for field in fields:
        value = row.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _remaining_text(row: dict[str, Any]) -> str:
    """Fallback when the index has no known content field: join other strings."""
    parts = [
        value.strip()
        for key, value in row.items()
        if isinstance(value, str) and value.strip() and key not in _METADATA_FIELDS
    ]
    return " ".join(parts)


def build_knowledge_client(settings: Settings) -> SearchKnowledgeClient | None:
    """Return an Azure AI Search client when configured, else None."""
    if not settings.knowledge_endpoint:
        return None
    return SearchKnowledgeClient(
        settings.knowledge_endpoint,
        settings.knowledge_index,
        api_version=settings.knowledge_api_version,
        api_key=settings.knowledge_api_key,
        token_scope=settings.knowledge_token_scope,
    )
