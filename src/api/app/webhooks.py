"""Signed webhooks for local and self-hosted Ecosphere.

A tenant registers an HTTPS URL (or localhost HTTP for local tests) and the
event names it wants. Each registration gets one signing secret, shown once.
Delivery sends JSON with ``X-Ecosphere-Signature: t=<unix>,v1=<hex>`` where
the signed value is HMAC-SHA256(secret, "<t>.<raw body>"). Receivers should
verify the signature and reject old timestamps.

Limits: the registry is process memory, there is one delivery attempt per
event with a short timeout, and there is no retry queue or dead-letter store.
The route and the ``webhook.test`` event are real; a receiver outside this
machine is not verified by the repo tests.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import threading
import time
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from typing import Any, Callable

EVENTS = (
    "agents.run",
    "cloud.plan.created",
    "cloud.plan.approved",
    "arch.swarm.run",
    "webhook.test",
)
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
MAX_WEBHOOKS_PER_USER = 3
SIGNATURE_HEADER = "X-Ecosphere-Signature"
WEBHOOK_CAVEAT = (
    "Local in-process webhook registry: one HTTP attempt per event, no retry queue, "
    "and no delivery to a real external receiver is verified by tests."
)


class WebhookError(ValueError):
    """Invalid webhook registration or unknown webhook id."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def validate_url(url: str) -> str:
    """Allow https anywhere and http only for localhost."""
    value = (url or "").strip()
    if len(value) > 2048:
        raise WebhookError("Webhook URL is too long (max 2048 characters).")
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise WebhookError("Webhook URL must be an absolute http(s) URL.")
    if parsed.username or parsed.password:
        raise WebhookError("Webhook URL must not contain credentials.")
    if parsed.scheme == "http" and parsed.hostname.lower() not in LOCAL_HOSTS:
        raise WebhookError("Plain http is allowed only for localhost. Use https for a remote receiver.")
    return value


def sign_payload(secret: str, timestamp: str, body: bytes) -> str:
    """Return the v1 HMAC-SHA256 signature for one timestamp and body."""
    message = f"{timestamp}.".encode("utf-8") + body
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_signature(secret: str, header: str, body: bytes, *, now: float | None = None, tolerance: int = 300) -> bool:
    """Verify ``t=<unix>,v1=<hex>`` against a body and a 5-minute window."""
    parts: dict[str, str] = {}
    for piece in (header or "").split(","):
        if "=" in piece:
            name, value = piece.split("=", 1)
            parts[name.strip()] = value.strip()
    timestamp = parts.get("t", "")
    signature = parts.get("v1", "")
    if not timestamp.isdigit() or not signature:
        return False
    current = time.time() if now is None else now
    if abs(current - int(timestamp)) > tolerance:
        return False
    expected = sign_payload(secret, timestamp, body)
    return hmac.compare_digest(expected, signature)


def _default_deliver(url: str, body: bytes, headers: dict[str, str], timeout: float) -> dict[str, Any]:
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - URL validated by validate_url
        response.read(1024)
        return {"ok": True, "status": response.status}


class WebhookRegistry:
    """Thread-safe in-memory webhook registrations and deliveries."""

    def __init__(
        self,
        *,
        deliver_fn: Callable[[str, bytes, dict[str, str], float], dict[str, Any]] | None = None,
        timeout: float = 3.0,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._lock = threading.RLock()
        self._items: dict[str, dict[str, Any]] = {}
        self._deliver = deliver_fn or _default_deliver
        self.timeout = timeout
        self._now = clock or _utc_now

    def register(self, *, tenant_id: str, user_id: str, url: str, events: list[str]) -> dict[str, Any]:
        clean_url = validate_url(url)
        clean_events = sorted(set(events or []))
        if not clean_events:
            raise WebhookError("Choose at least one event.")
        unknown = [event for event in clean_events if event not in EVENTS]
        if unknown:
            raise WebhookError(f"Unknown event(s): {', '.join(unknown)}. Known: {', '.join(EVENTS)}.")
        with self._lock:
            mine = [row for row in self._items.values() if row["tenant_id"] == tenant_id and row["user_id"] == user_id]
            if len(mine) >= MAX_WEBHOOKS_PER_USER:
                raise WebhookError(f"At most {MAX_WEBHOOKS_PER_USER} webhooks per user.")
            secret = "whsec_" + secrets.token_hex(24)
            webhook_id = "wh_" + uuid.uuid4().hex[:12]
            row = {
                "id": webhook_id,
                "tenant_id": tenant_id,
                "user_id": user_id,
                "url": clean_url,
                "events": clean_events,
                "secret": secret,
                "created_at": self._now().isoformat(),
                "last_delivery": None,
            }
            self._items[webhook_id] = row
            return self._public(row, include_secret=True)

    @staticmethod
    def _public(row: dict[str, Any], *, include_secret: bool = False) -> dict[str, Any]:
        public = {
            "id": row["id"],
            "url": row["url"],
            "events": list(row["events"]),
            "created_at": row["created_at"],
            "last_delivery": row["last_delivery"],
            "signature_header": SIGNATURE_HEADER,
        }
        if include_secret:
            public["secret"] = row["secret"]
            public["secret_note"] = "Show once. Store it in your receiver to verify signatures."
        return public

    def list(self, *, tenant_id: str, user_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = [
                self._public(row)
                for row in self._items.values()
                if row["tenant_id"] == tenant_id and row["user_id"] == user_id
            ]
        rows.sort(key=lambda row: row["created_at"])
        return rows

    def get(self, *, tenant_id: str, user_id: str, webhook_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._items.get(webhook_id)
            if row is None or row["tenant_id"] != tenant_id or row["user_id"] != user_id:
                return None
            return dict(row)

    def delete(self, *, tenant_id: str, user_id: str, webhook_id: str) -> bool:
        with self._lock:
            row = self._items.get(webhook_id)
            if row is None or row["tenant_id"] != tenant_id or row["user_id"] != user_id:
                return False
            self._items.pop(webhook_id, None)
            return True

    def deliver(self, row: dict[str, Any], event: str, data: dict[str, Any]) -> dict[str, Any]:
        """Send one signed event to one registration and record the result."""
        delivery_id = "del_" + uuid.uuid4().hex[:12]
        timestamp = str(int(self._now().timestamp()))
        payload = {
            "id": delivery_id,
            "event": event,
            "tenant_id": row["tenant_id"],
            "user_id": row["user_id"],
            "created_at": self._now().isoformat(),
            "data": data,
        }
        body = json.dumps(payload, separators=(",", ":"), default=str).encode("utf-8")
        signature = sign_payload(row["secret"], timestamp, body)
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "Ecosphere-Webhook/1",
            "X-Ecosphere-Event": event,
            "X-Ecosphere-Delivery": delivery_id,
            "X-Ecosphere-Timestamp": timestamp,
            SIGNATURE_HEADER: f"t={timestamp},v1={signature}",
        }
        try:
            outcome = self._deliver(row["url"], body, headers, self.timeout)
            ok = bool(outcome.get("ok"))
            status = outcome.get("status")
            error = None if ok else outcome.get("error", "delivery failed")
        except Exception as exc:  # one failed receiver must not break the API call
            ok = False
            status = None
            error = f"{type(exc).__name__}: {exc}"
        result = {
            "delivery_id": delivery_id,
            "webhook_id": row["id"],
            "url": row["url"],
            "event": event,
            "ok": ok,
            "status": status,
            "error": error,
            "timestamp": timestamp,
            "signature_header": SIGNATURE_HEADER,
            "signature": f"t={timestamp},v1={signature}",
        }
        with self._lock:
            current = self._items.get(row["id"])
            if current is not None:
                current["last_delivery"] = {
                    "delivery_id": delivery_id,
                    "event": event,
                    "ok": ok,
                    "status": status,
                    "at": self._now().isoformat(),
                }
        return result

    def dispatch(self, *, tenant_id: str, user_id: str, event: str, data: dict[str, Any]) -> list[dict[str, Any]]:
        """Deliver one event to every matching registration for this user."""
        if event not in EVENTS:
            return []
        with self._lock:
            rows = [
                dict(row)
                for row in self._items.values()
                if row["tenant_id"] == tenant_id and row["user_id"] == user_id and event in row["events"]
            ]
        return [self.deliver(row, event, data) for row in rows]
