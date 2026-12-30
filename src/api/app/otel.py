"""OpenTelemetry GenAI-style trace records and OTLP/HTTP JSON export.

Team run results become spans with GenAI semantic-convention style names and
attributes: an ``invoke_agent`` root span plus one child span per agent step.
The JSON payload follows the OTLP/HTTP JSON trace shape (``resourceSpans`` ->
``scopeSpans`` -> ``spans``) with trace ids, span ids, parent ids, Unix nano
timestamps, and typed attributes.

Local mode keeps a bounded, per-user trace list in process memory and returns
the OTLP JSON. When ``ECOSPHERE_OTEL_ENDPOINT`` is set, ``POST
/v1/observability/export`` sends the same JSON to ``<endpoint>/v1/traces``.
No OpenTelemetry collector or vendor backend is contacted in tests; a live
export is not verified.
"""

from __future__ import annotations

import hashlib
import json
import threading
import urllib.request
from datetime import datetime, timezone
from typing import Any

OTEL_CAVEAT = (
    "OTLP/HTTP JSON shaped from local run records with GenAI-style attribute names. "
    "OpenTelemetry collector, Azure Monitor, and vendor backend export are not verified."
)


def _hex(value: str, length: int) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:length]


def _nano(iso: str) -> int:
    try:
        parsed = datetime.fromisoformat(iso)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return int(parsed.timestamp() * 1_000_000_000)
    except ValueError:
        return int(datetime.now(timezone.utc).timestamp() * 1_000_000_000)


def _attr(key: str, value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"key": key, "value": {"boolValue": value}}
    if isinstance(value, int):
        return {"key": key, "value": {"intValue": str(value)}}
    if isinstance(value, float):
        return {"key": key, "value": {"doubleValue": value}}
    if isinstance(value, (list, tuple)):
        return {"key": key, "value": {"arrayValue": {"values": [{"stringValue": str(item)} for item in value]}}}
    return {"key": key, "value": {"stringValue": str(value)}}


def _span(
    *,
    trace_id: str,
    span_id: str,
    parent_span_id: str | None,
    name: str,
    start_ns: int,
    end_ns: int,
    attributes: dict[str, Any],
    status_code: int = 1,
) -> dict[str, Any]:
    span: dict[str, Any] = {
        "traceId": trace_id,
        "spanId": span_id,
        "name": name,
        "kind": 1,
        "startTimeUnixNano": str(max(0, start_ns)),
        "endTimeUnixNano": str(max(start_ns, end_ns)),
        "attributes": [_attr(key, value) for key, value in attributes.items() if value is not None],
        "status": {"code": status_code},
    }
    if parent_span_id:
        span["parentSpanId"] = parent_span_id
    return span


def spans_from_run(result: dict[str, Any]) -> list[dict[str, Any]]:
    """Turn one team run result into OTLP spans (not yet wrapped in a resource)."""
    run_id = str(result.get("run_id", "run_unknown"))
    trace_id = _hex(f"trace:{run_id}", 32)
    root_id = _hex(f"span:{run_id}:root", 16)
    duration_ms = int(result.get("duration_ms", 0) or 0)
    now_ns = int(datetime.now(timezone.utc).timestamp() * 1_000_000_000)
    root_start = now_ns - duration_ms * 1_000_000
    root_end = now_ns
    route = result.get("route") or "unknown"
    root_attrs = {
        "gen_ai.operation.name": "invoke_agent",
        "gen_ai.system": "ecosphere",
        "gen_ai.agent.name": "ecosphere.team",
        "gen_ai.agent.id": "ecosphere.team",
        "gen_ai.request.model": result.get("answer_model") or "deterministic",
        "gen_ai.response.finish_reasons": [result.get("answer_source") or "deterministic"],
        "ecosphere.run_id": run_id,
        "ecosphere.route": route,
        "ecosphere.answer_source": result.get("answer_source") or "deterministic",
        "ecosphere.hops": int(result.get("hops", 0) or 0),
        "ecosphere.audit_chain_valid": bool(result.get("audit_chain_valid", False)),
    }
    spans = [
        _span(
            trace_id=trace_id,
            span_id=root_id,
            parent_span_id=None,
            name=f"invoke_agent ecosphere.team {route}",
            start_ns=root_start,
            end_ns=root_end,
            attributes=root_attrs,
            status_code=2 if any(step.get("status") in {"blocked", "error"} for step in result.get("agents", [])) else 1,
        )
    ]
    previous_ms = 0
    for index, step in enumerate(result.get("agents", [])):
        cumulative_ms = int(step.get("ms", previous_ms) or previous_ms)
        step_end = root_start + cumulative_ms * 1_000_000
        step_start = root_start + previous_ms * 1_000_000
        previous_ms = max(previous_ms, cumulative_ms)
        agent = str(step.get("agent", f"agent_{index}"))
        attrs = {
            "gen_ai.operation.name": "invoke_agent",
            "gen_ai.system": "ecosphere",
            "gen_ai.agent.name": step.get("name") or agent,
            "gen_ai.agent.id": agent,
            "ecosphere.run_id": run_id,
            "ecosphere.step.index": index,
            "ecosphere.step.status": step.get("status") or "ok",
            "ecosphere.handoff.to": step.get("handoff_to"),
        }
        spans.append(
            _span(
                trace_id=trace_id,
                span_id=_hex(f"span:{run_id}:{index}:{agent}", 16),
                parent_span_id=root_id,
                name=f"invoke_agent {agent}",
                start_ns=step_start,
                end_ns=step_end,
                attributes=attrs,
                status_code=2 if step.get("status") == "blocked" else 1,
            )
        )
    return spans


def build_otlp_payload(
    run_results: list[dict[str, Any]],
    *,
    service_name: str = "ecosphere",
    version: str = "",
) -> dict[str, Any]:
    """Build one OTLP/HTTP JSON trace export payload from run results."""
    all_spans: list[dict[str, Any]] = []
    for result in run_results:
        all_spans.extend(spans_from_run(result))
    resource = {
        "attributes": [
            _attr("service.name", service_name),
            _attr("service.version", version or "unknown"),
            _attr("telemetry.sdk.name", "ecosphere-local"),
            _attr("telemetry.sdk.language", "python"),
        ]
    }
    return {
        "resourceSpans": [
            {
                "resource": resource,
                "scopeSpans": [
                    {
                        "scope": {"name": "ecosphere.genai", "version": version or "unknown"},
                        "spans": all_spans,
                    }
                ],
            }
        ]
    }


def span_count(payload: dict[str, Any]) -> int:
    return sum(
        len(scope.get("spans", []))
        for resource in payload.get("resourceSpans", [])
        for scope in resource.get("scopeSpans", [])
    )


class TraceStore:
    """Bounded per-user store of recent team run results for OTLP export."""

    def __init__(self, *, max_traces: int = 100) -> None:
        self._lock = threading.RLock()
        self._items: list[dict[str, Any]] = []
        self.max_traces = max(1, max_traces)

    def record(self, *, tenant_id: str, user_id: str, result: dict[str, Any]) -> int:
        with self._lock:
            self._items.append({"tenant_id": tenant_id, "user_id": user_id, "result": result})
            if len(self._items) > self.max_traces:
                self._items = self._items[-self.max_traces :]
        return len(spans_from_run(result))

    def recent(self, *, tenant_id: str, user_id: str, limit: int = 10) -> list[dict[str, Any]]:
        with self._lock:
            rows = [
                item["result"]
                for item in self._items
                if item["tenant_id"] == tenant_id and item["user_id"] == user_id
            ]
        return rows[-max(1, limit) :]

    def view(
        self,
        *,
        tenant_id: str,
        user_id: str,
        limit: int,
        endpoint: str,
        service_name: str,
        version: str,
    ) -> dict[str, Any]:
        results = self.recent(tenant_id=tenant_id, user_id=user_id, limit=limit)
        payload = build_otlp_payload(results, service_name=service_name, version=version)
        return {
            "mode": "otlp-http" if endpoint else "local",
            "endpoint_configured": bool(endpoint),
            "export_path": "/v1/observability/export",
            "service_name": service_name,
            "traces": [
                {
                    "run_id": row.get("run_id"),
                    "route": row.get("route"),
                    "hops": row.get("hops"),
                    "answer_source": row.get("answer_source"),
                    "duration_ms": row.get("duration_ms"),
                    "trace_id": _hex(f"trace:{row.get('run_id', '')}", 32),
                }
                for row in results
            ],
            "trace_count": len(results),
            "span_count": span_count(payload),
            "otlp": payload,
            "caveat": OTEL_CAVEAT,
        }


def export_otlp(payload: dict[str, Any], endpoint: str, *, timeout: float = 5.0) -> dict[str, Any]:
    """POST an OTLP/HTTP JSON payload to ``<endpoint>/v1/traces``."""
    url = endpoint.rstrip("/") + "/v1/traces"
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "Ecosphere-OTLP/1"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - operator-configured endpoint
        response.read(1024)
        return {"ok": True, "status": response.status, "url": url}
