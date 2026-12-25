"""Tiny Ecosphere memory client for Python agents.

Copy this file into your project, or use it as a reference for another
language. It needs only httpx (pip install httpx).

Run the demo against a local API:

    cd src/api && uvicorn app.main:app --port 8000     # in one terminal
    python samples/agent_client.py                     # in another terminal
"""

from __future__ import annotations

import os
from typing import Any

import httpx

DEFAULT_API = os.getenv("ECOSPHERE_API_URL", "http://localhost:8000")
DEFAULT_TENANT = os.getenv("ECOSPHERE_TENANT", "contoso")
DEFAULT_USER = os.getenv("ECOSPHERE_USER", "u_482")


class EcosphereError(Exception):
    """Raised when the API returns an error (for example 422 for a secret)."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail


class EcosphereClient:
    """Memory API client. Identity goes in headers, never in the body."""

    def __init__(
        self,
        base_url: str = DEFAULT_API,
        tenant: str = DEFAULT_TENANT,
        user: str = DEFAULT_USER,
        timeout: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.tenant = tenant
        self.user = user
        self._http = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            headers={
                "Content-Type": "application/json",
                "X-Ecosphere-Tenant": tenant,
                "X-Ecosphere-User": user,
            },
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        response = self._http.request(method, path, **kwargs)
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            raise EcosphereError(response.status_code, detail)
        return response.json() if response.content else None

    # -- one-call harness (receive -> extract -> remember -> recall -> answer) --
    def turn(self, message: str, session_id: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"message": message}
        if session_id:
            body["session_id"] = session_id
        return self._request("POST", "/v1/memory/turn", json=body)

    # -- direct memory operations (for your own agent loop) --------------------
    def remember(
        self,
        type: str,
        content: str,
        key: str | None = None,
        confidence: float = 0.8,
        ttl_days: int | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"type": type, "content": content, "confidence": confidence}
        if key:
            body["key"] = key
        if ttl_days is not None:
            body["ttl_days"] = ttl_days
        return self._request("POST", "/v1/memory/remember", json=body)

    def recall(
        self,
        query: str,
        limit: int = 5,
        types: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        body: dict[str, Any] = {"query": query, "limit": limit}
        if types:
            body["types"] = types
        return self._request("POST", "/v1/memory/recall", json=body)["hits"]

    def forget(
        self,
        key: str | None = None,
        ids: list[str] | None = None,
        everything: bool = False,
    ) -> int:
        body: dict[str, Any] = {"everything": everything}
        if key:
            body["key"] = key
        if ids:
            body["ids"] = ids
        return self._request("POST", "/v1/memory/forget", json=body)["deleted"]

    # -- governance ------------------------------------------------------------
    def items(self, include_inactive: bool = False) -> list[dict[str, Any]]:
        return self._request(
            "GET", "/v1/memory/items", params={"include_inactive": include_inactive}
        )

    def export_user(self) -> dict[str, Any]:
        """All memories and audit events for this user (data access request)."""
        return self._request("GET", "/v1/memory/export")

    def usage(self) -> dict[str, Any]:
        return self._request("GET", "/v1/usage")

    def audit(self, limit: int = 50) -> list[dict[str, Any]]:
        return self._request("GET", "/v1/memory/audit", params={"limit": limit})

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "EcosphereClient":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()


def _demo() -> None:
    with EcosphereClient() as client:
        print(f"API: {client.base_url}  tenant: {client.tenant}  user: {client.user}")
        client.forget(everything=True)

        turn = client.turn("I prefer EUR currency and short answers.")
        print("1. remember:", turn["answer"])

        # A new session id = no chat history. Only stored memory is used.
        turn = client.turn("Which currency should I use?", session_id="sess_new")
        print("2. recall:  ", turn["answer"].replace("\n", " "))

        turn = client.turn("From now on I prefer USD currency.")
        print("3. supersede:", turn["answer"])

        turn = client.turn("Which currency should I use?")
        print("4. recall again:", turn["answer"].replace("\n", " "))

        print("5. forget:  ", client.forget(key="currency"), "item(s)")
        turn = client.turn("Which currency should I use?")
        print("6. recall after forget:", turn["answer"])

        secret = client.turn("password=hunter2")
        print("7. secret refused:", bool(secret["rejected"]))
        print("8. audit events:", [event["event"] for event in client.audit(limit=5)])
        print("9. usage:", client.usage()["counters"])
        print("10. export items:", len(client.export_user()["items"]))


if __name__ == "__main__":
    _demo()
