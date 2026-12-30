"""Idempotency keys for mutating API calls.

A client sends an ``Idempotency-Key`` header on a POST, PUT, PATCH, or DELETE
call. The first successful response is stored for 24 hours in process memory.
A repeat with the same tenant, user, method, path, key, and body returns the
stored response and adds ``Idempotent-Replayed: true``. The same key with a
different body returns 409. Two calls with the same key in flight at once return
409 for the second call.

This is a local, single-process guard. In Azure, API Management or a shared
store must own the key table when more than one replica runs. Streaming routes
(``/stream``) and admin routes are not cached.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

KEY_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,80}$")
MUTATING = {"POST", "PUT", "PATCH", "DELETE"}
TTL_SECONDS = 24 * 60 * 60
MAX_ENTRIES = 500

ASGIApp = Callable[[dict[str, Any], Callable[[], Awaitable[dict[str, Any]]], Callable[[dict[str, Any]], Awaitable[None]]], Awaitable[None]]


@dataclass
class _Cached:
    fingerprint: str
    status: int
    headers: list[tuple[bytes, bytes]]
    body: bytes
    stored_at: float


def _header(scope: dict[str, Any], name: bytes) -> str | None:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            return value.decode("latin-1")
    return None


def _json_response(status: int, body: dict[str, Any]) -> tuple[int, list[tuple[bytes, bytes]], bytes]:
    payload = json.dumps(body).encode("utf-8")
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(payload)).encode())]
    return status, headers, payload


class IdempotencyMiddleware:
    """Pure ASGI middleware with an in-memory key table."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        ttl_seconds: int = TTL_SECONDS,
        max_entries: int = MAX_ENTRIES,
        now: Callable[[], float] | None = None,
        telemetry: Any = None,
    ) -> None:
        self.app = app
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._now = now or time.monotonic
        self.telemetry = telemetry
        self._lock = threading.RLock()
        self._items: dict[tuple[str, str, str, str, str], _Cached] = {}
        self._inflight: set[tuple[str, str, str, str, str]] = set()

    def _prune(self) -> None:
        cutoff = self._now() - self.ttl_seconds
        expired = [key for key, item in self._items.items() if item.stored_at < cutoff]
        for key in expired:
            self._items.pop(key, None)
        if len(self._items) > self.max_entries:
            oldest = sorted(self._items.items(), key=lambda pair: pair[1].stored_at)
            for key, _item in oldest[: len(self._items) - self.max_entries]:
                self._items.pop(key, None)

    def stats(self) -> dict[str, int]:
        with self._lock:
            self._prune()
            return {"cached": len(self._items), "inflight": len(self._inflight)}

    async def _send(self, send: Callable[[dict[str, Any]], Awaitable[None]], status: int, headers: list[tuple[bytes, bytes]], body: bytes) -> None:
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body, "more_body": False})

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        method = scope.get("method", "GET").upper()
        path = scope.get("path", "")
        if method not in MUTATING or not path.startswith("/v1/") or path.endswith("/stream") or path.startswith("/v1/admin"):
            return await self.app(scope, receive, send)
        raw_key = _header(scope, b"idempotency-key")
        if raw_key is None:
            return await self.app(scope, receive, send)
        key = raw_key.strip()
        if not KEY_RE.fullmatch(key):
            status, headers, body = _json_response(
                400,
                {"detail": "Idempotency-Key must be 1-80 characters: letters, digits, '.', '_', ':', or '-'."},
            )
            return await self._send(send, status, headers, body)
        tenant = (_header(scope, b"x-ecosphere-tenant") or "").strip()
        user = (_header(scope, b"x-ecosphere-user") or "").strip()
        if not tenant or not user:
            return await self.app(scope, receive, send)

        chunks: list[bytes] = []
        while True:
            message = await receive()
            if message["type"] != "http.request":
                break
            chunks.append(message.get("body", b""))
            if not message.get("more_body", False):
                break
        body = b"".join(chunks)
        fingerprint = hashlib.sha256(
            f"{method}\n{path}\n".encode("utf-8") + body
        ).hexdigest()
        storage_key = (tenant, user, method, path, key)

        conflict = False
        replay: _Cached | None = None
        inflight = False
        with self._lock:
            self._prune()
            cached = self._items.get(storage_key)
            if cached is not None:
                if cached.fingerprint != fingerprint:
                    conflict = True
                else:
                    replay = cached
            elif storage_key in self._inflight:
                inflight = True
            else:
                self._inflight.add(storage_key)

        if replay is not None:
            if self.telemetry is not None:
                self.telemetry.count("idempotent_replays", tenant_id=tenant, user_id=user)
            headers = list(replay.headers) + [(b"idempotent-replayed", b"true")]
            return await self._send(send, replay.status, headers, replay.body)
        if conflict:
            status, headers, error_body = _json_response(
                409,
                {"detail": "Idempotency-Key was already used with a different request body."},
            )
            return await self._send(send, status, headers, error_body)
        if inflight:
            status, headers, error_body = _json_response(
                409,
                {"detail": "A request with this Idempotency-Key is still in progress. Retry after it completes."},
            )
            return await self._send(send, status, headers, error_body)

        sent = False

        async def replay_receive() -> dict[str, Any]:
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": body, "more_body": False}
            return {"type": "http.disconnect"}

        response_status = 500
        response_headers: list[tuple[bytes, bytes]] = []
        response_chunks: list[bytes] = []

        async def capture_send(message: dict[str, Any]) -> None:
            nonlocal response_status, response_headers
            if message["type"] == "http.response.start":
                response_status = int(message["status"])
                response_headers = [(bytes(k), bytes(v)) for k, v in message.get("headers", [])]
            elif message["type"] == "http.response.body":
                response_chunks.append(message.get("body", b""))
            await send(message)

        try:
            await self.app(scope, replay_receive, capture_send)
        except Exception:
            with self._lock:
                self._inflight.discard(storage_key)
            raise

        with self._lock:
            self._inflight.discard(storage_key)
            if 200 <= response_status < 300:
                self._items[storage_key] = _Cached(
                    fingerprint=fingerprint,
                    status=response_status,
                    headers=response_headers,
                    body=b"".join(response_chunks),
                    stored_at=self._now(),
                )
                self._prune()
