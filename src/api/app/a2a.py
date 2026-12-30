"""Agent2Agent (A2A) card and JSON-RPC helpers.

This is a working A2A-shaped surface over the existing bounded team: one public
agent card, JSON-RPC ``message/send``, streaming ``message/stream``, and
``tasks/get``. It follows the public A2A message/part/task shapes, but the repo
does not run an external A2A client or the official conformance suite. Treat it
as a compatible subset, not a certified A2A implementation.
"""

from __future__ import annotations

import hashlib
from typing import Any

A2A_CAVEAT = (
    "Working A2A-shaped JSON-RPC endpoint over the local team. External A2A clients, "
    "push notification receivers, and the official conformance suite are not verified."
)
A2A_SKILLS = [
    {
        "id": "memory",
        "name": "Governed memory turn",
        "description": "Remember, recall, supersede, forget, and refuse secrets with an audit trail.",
        "tags": ["memory", "audit", "guardrails"],
        "examples": ["Remember that I prefer EUR currency.", "Which currency should I use?"],
    },
    {
        "id": "cloud-plan",
        "name": "Cloud deployment plan",
        "description": "Turn a requirement into a proposed plan with a second-user approval gate. Never deploys.",
        "tags": ["planner", "azure", "human-in-the-loop"],
        "examples": ["Plan a chat assistant for 800 users in the EU."],
    },
    {
        "id": "architecture-review",
        "name": "Architecture demand catalog",
        "description": "Read the 60-agent architecture swarm's demand catalog and shipped status.",
        "tags": ["architecture", "review"],
        "examples": ["List the architecture demands."],
    },
]


def agent_card(*, base_url: str, version: str) -> dict[str, Any]:
    """Public A2A agent card."""
    url = base_url.rstrip("/")
    return {
        "name": "Ecosphere governed agent team",
        "description": (
            "Bounded six-agent team with governed memory, audit hash chain, and a plan-only "
            "cloud planner. No agent deploys infrastructure."
        ),
        "url": url + "/a2a",
        "version": version,
        "protocolVersion": "0.3.0",
        "preferredTransport": "JSONRPC",
        "provider": {"organization": "Ecosphere contributors", "url": "https://github.com/NatwarUpadhyay/azure-ecosphere"},
        "documentationUrl": "https://github.com/NatwarUpadhyay/azure-ecosphere/blob/main/docs/agent-interop-and-ops.md",
        "capabilities": {
            "streaming": True,
            "pushNotifications": False,
            "stateTransitionHistory": False,
        },
        "defaultInputModes": ["text/plain"],
        "defaultOutputModes": ["text/plain"],
        "skills": A2A_SKILLS,
        "securitySchemes": {
            "ecosphereTenant": {"type": "apiKey", "in": "header", "name": "X-Ecosphere-Tenant"},
            "ecosphereUser": {"type": "apiKey", "in": "header", "name": "X-Ecosphere-User"},
        },
        "security": [{"ecosphereTenant": [], "ecosphereUser": []}],
        "x-ecosphere": {
            "mode": "local-or-self-hosted",
            "caveat": A2A_CAVEAT,
            "jsonrpcMethods": ["message/send", "message/stream", "tasks/get"],
        },
    }


def jsonrpc_error(request_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    error: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


def extract_message(params: Any) -> tuple[str, str]:
    """Return (text, messageId) from A2A ``message/send`` params or raise ValueError."""
    if not isinstance(params, dict):
        raise ValueError("params must be an object with a message.")
    message = params.get("message")
    if not isinstance(message, dict):
        raise ValueError("params.message is required.")
    parts = message.get("parts")
    if not isinstance(parts, list) or not parts:
        raise ValueError("message.parts must be a non-empty list.")
    texts: list[str] = []
    for part in parts:
        if not isinstance(part, dict):
            raise ValueError("Each message part must be an object.")
        kind = part.get("kind", part.get("type"))
        if kind == "text":
            value = part.get("text")
            if isinstance(value, str):
                texts.append(value)
    text = "\n".join(texts).strip()
    if not text:
        raise ValueError("The message needs at least one text part.")
    if len(text) > 4000:
        raise ValueError("The message text is longer than 4000 characters.")
    message_id = str(message.get("messageId") or "")
    return text, message_id


def context_id_for(*, tenant_id: str, user_id: str, message: str) -> str:
    digest = hashlib.sha256(f"{tenant_id}\n{user_id}\n{message}".encode("utf-8")).hexdigest()[:16]
    return "ctx_" + digest


def _text_message(text: str, *, role: str = "agent", message_id: str | None = None) -> dict[str, Any]:
    return {
        "kind": "message",
        "role": role,
        "messageId": message_id or "msg_" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
        "parts": [{"kind": "text", "text": text}],
    }


def task_from_result(result: dict[str, Any], *, context_id: str) -> dict[str, Any]:
    """Build an A2A Task with a completed status and one text artifact."""
    run_id = str(result.get("run_id", "run_unknown"))
    answer = str(result.get("answer", ""))
    return {
        "kind": "task",
        "id": run_id,
        "contextId": context_id,
        "status": {
            "state": "completed",
            "message": _text_message(answer),
        },
        "artifacts": [
            {
                "artifactId": "art_" + run_id,
                "name": "answer",
                "parts": [{"kind": "text", "text": answer}],
            }
        ],
        "metadata": {
            "route": result.get("route"),
            "answer_source": result.get("answer_source"),
            "run_id": run_id,
            "hops": result.get("hops"),
            "audit_chain_valid": result.get("audit_chain_valid"),
            "not_verified": result.get("not_verified"),
        },
    }


def working_task(task_id: str, *, context_id: str, detail: str) -> dict[str, Any]:
    return {
        "kind": "task",
        "id": task_id,
        "contextId": context_id,
        "status": {"state": "working", "message": _text_message(detail)},
    }


def status_event(task_id: str, *, context_id: str, state: str, text: str, final: bool) -> dict[str, Any]:
    return {
        "kind": "status-update",
        "taskId": task_id,
        "contextId": context_id,
        "status": {"state": state, "message": _text_message(text)},
        "final": final,
    }


def artifact_event(task_id: str, *, context_id: str, answer: str) -> dict[str, Any]:
    return {
        "kind": "artifact-update",
        "taskId": task_id,
        "contextId": context_id,
        "artifact": {
            "artifactId": "art_" + task_id,
            "name": "answer",
            "parts": [{"kind": "text", "text": answer}],
        },
        "append": False,
        "lastChunk": True,
    }
