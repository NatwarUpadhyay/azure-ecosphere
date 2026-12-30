"""Per-agent identity records and locally signed agent tokens.

The team roster is mapped to stable agent ids and one blueprint id per tenant,
in the shape used by an Entra Agent ID blueprint. In local mode the API issues
and verifies its own HS256 tokens with the same claims an agent workload token
would carry (subject, agent, tenant, user, blueprint, scope, expiry).

What this is not: no Microsoft Graph call, no Entra Agent ID provisioning, and
no validation of a real Entra-issued token. When ``ECOSPHERE_ENTRA_TENANT_ID``
is set the manifest says an Entra blueprint is configured, but live proof is
still false. See docs/agent-interop-and-ops.md.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid
from typing import Any, Callable

from .orchestrator import AGENT_BY_ID, TEAM

IDENTITY_CAVEAT = (
    "Local HS256 agent tokens and deterministic blueprint ids. Live Microsoft Entra Agent ID "
    "provisioning, token issuance, and Graph policy checks are not verified."
)
_NAMESPACE = uuid.UUID("4f2c8a38-0d2f-5d6e-9f6a-1f3f6c8b7a10")
_ISSUER = "ecosphere-local"
_AUDIENCE = "ecosphere-api"


class AgentIdentityError(ValueError):
    """Unknown agent or invalid token request."""


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def blueprint_id(tenant_id: str) -> str:
    """Stable blueprint id for one tenant (UUIDv5, not an Entra object id)."""
    return str(uuid.uuid5(_NAMESPACE, f"blueprint:{tenant_id}"))


def agent_id(tenant_id: str, agent: str) -> str:
    """Stable agent id for one tenant and roster agent (UUIDv5)."""
    return str(uuid.uuid5(_NAMESPACE, f"agent:{tenant_id}:{agent}"))


class AgentIdentityService:
    """Issue and verify local agent identity tokens."""

    def __init__(
        self,
        secret: str | None = None,
        *,
        clock: Callable[[], float] | None = None,
        entra_tenant_id: str = "",
        blueprint_app_id: str = "",
        default_ttl_seconds: int = 900,
    ) -> None:
        self._secret = (secret or secrets.token_urlsafe(32)).encode("utf-8")
        self._now = clock or time.time
        self.entra_tenant_id = entra_tenant_id.strip()
        self.blueprint_app_id = blueprint_app_id.strip()
        self.default_ttl_seconds = max(1, default_ttl_seconds)

    @property
    def mode(self) -> str:
        return "entra-blueprint-configured" if self.entra_tenant_id else "local-signed"

    def identities(self, tenant_id: str) -> dict[str, Any]:
        """Return the tenant blueprint, one identity per team agent, and caveat."""
        bp = blueprint_id(tenant_id)
        rows = []
        for agent in TEAM:
            rows.append(
                {
                    "agent": agent["id"],
                    "name": agent["name"],
                    "agent_id": agent_id(tenant_id, agent["id"]),
                    "blueprint_id": bp,
                    "credential_scope": agent["credential"],
                    "tools": list(agent["tools"]),
                    "token_endpoint": "/v1/agents/identity/token",
                    "verify_endpoint": "/v1/agents/identity/verify",
                }
            )
        return {
            "tenant_id": tenant_id,
            "blueprint_id": bp,
            "mode": self.mode,
            "issuer": _ISSUER,
            "audience": _AUDIENCE,
            "entra": {
                "tenant_id": self.entra_tenant_id or None,
                "blueprint_app_id": self.blueprint_app_id or None,
                "live_verified": False,
                "note": "Manifest only. No Microsoft Graph call is made.",
            },
            "token_signing": "HS256 local secret (not an Entra token)",
            "agents": rows,
            "caveat": IDENTITY_CAVEAT,
        }

    def issue(self, *, tenant_id: str, user_id: str, agent: str, ttl_seconds: int | None = None) -> dict[str, Any]:
        """Issue a short-lived local token for one roster agent."""
        meta = AGENT_BY_ID.get(agent)
        if meta is None or agent not in {row["id"] for row in TEAM}:
            raise AgentIdentityError(f"Unknown team agent '{agent}'.")
        ttl = self.default_ttl_seconds if ttl_seconds is None else int(ttl_seconds)
        if ttl < 1 or ttl > 3600:
            raise AgentIdentityError("Token lifetime must be between 1 and 3600 seconds.")
        now = int(self._now())
        header = {"alg": "HS256", "typ": "JWT", "kid": "ecosphere-local-v1"}
        claims = {
            "iss": _ISSUER,
            "aud": _AUDIENCE,
            "sub": agent_id(tenant_id, agent),
            "jti": "agt_" + uuid.uuid4().hex[:16],
            "tenant_id": tenant_id,
            "user_id": user_id,
            "agent": agent,
            "blueprint_id": blueprint_id(tenant_id),
            "scope": meta["credential"],
            "iat": now,
            "exp": now + ttl,
        }
        signing_input = f"{_b64(json.dumps(header, separators=(',', ':')).encode())}.{_b64(json.dumps(claims, separators=(',', ':')).encode())}"
        signature = hmac.new(self._secret, signing_input.encode("ascii"), hashlib.sha256).digest()
        token = f"{signing_input}.{_b64(signature)}"
        return {
            "token": token,
            "token_type": "Bearer",
            "expires_in": ttl,
            "expires_at": now + ttl,
            "claims": claims,
            "mode": self.mode,
            "caveat": IDENTITY_CAVEAT,
        }

    def verify(self, token: str, *, tenant_id: str | None = None, user_id: str | None = None) -> dict[str, Any]:
        """Verify a local agent token. Never raises on a bad token."""
        def bad(reason: str) -> dict[str, Any]:
            return {"valid": False, "reason": reason, "claims": None, "mode": self.mode}

        try:
            parts = (token or "").split(".")
            if len(parts) != 3:
                return bad("malformed token")
            signing_input = f"{parts[0]}.{parts[1]}"
            expected = _b64(hmac.new(self._secret, signing_input.encode("ascii"), hashlib.sha256).digest())
            if not hmac.compare_digest(expected, parts[2]):
                return bad("bad signature")
            header = json.loads(_unb64(parts[0]))
            claims = json.loads(_unb64(parts[1]))
        except (ValueError, TypeError, json.JSONDecodeError):
            return bad("malformed token")
        if not isinstance(header, dict) or not isinstance(claims, dict):
            return bad("malformed token")
        if header.get("alg") != "HS256":
            return bad("unsupported algorithm")
        if claims.get("iss") != _ISSUER or claims.get("aud") != _AUDIENCE:
            return bad("wrong issuer or audience")
        if int(claims.get("exp", 0)) <= int(self._now()):
            return bad("token expired")
        if tenant_id is not None and claims.get("tenant_id") != tenant_id:
            return bad("tenant mismatch")
        if user_id is not None and claims.get("user_id") != user_id:
            return bad("user mismatch")
        if claims.get("agent") not in {row["id"] for row in TEAM}:
            return bad("unknown agent")
        if claims.get("sub") != agent_id(str(claims.get("tenant_id")), str(claims.get("agent"))):
            return bad("subject mismatch")
        if claims.get("blueprint_id") != blueprint_id(str(claims.get("tenant_id"))):
            return bad("blueprint mismatch")
        return {"valid": True, "reason": "ok", "claims": claims, "mode": self.mode}
