"""Usage counters, limits, and metrics for Ecosphere.

The telemetry object is process-local. It gives founders a simple cost guard
(daily turns per tenant, active items per user) and gives platform teams a
Prometheus-style /metrics endpoint plus a /v1/usage view.

In Azure, API Management applies the hard quota at the gateway. This guard
keeps one API instance honest and resets when the process restarts.
"""

from __future__ import annotations

import threading
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

Clock = Callable[[], datetime]

# Counter names used across the API. Keep this list short and stable.
COUNTERS = (
    "turns",
    "remembers",
    "recalls",
    "forgotten",
    "secret_refusals",
    "quota_rejections",
    "model_answers",
    "model_fallbacks",
    "exports",
    "mcp_calls",
    "embeddings",
    "knowledge_queries",
    "reviews",
    "purges",
    "plans_created",
    "plan_decisions",
    "context_previews",
    "agent_runs",
    "agent_handoffs",
    "agent_model_answers",
    "agent_model_fallbacks",
    "agent_resumes",
    "subagent_calls",
    "tool_denials",
    "vc_swarm_runs",
    "vc_critic_reviews",
    "arch_swarm_runs",
    "arch_agent_reviews",
    "idempotent_replays",
    "webhook_deliveries",
    "webhook_failures",
    "a2a_messages",
    "agent_tokens_issued",
    "otel_exports",
    "otel_export_failures",
    "learn_labs_run",
    "learn_labs_passed",
    "learn_simulations",
    "learn_mocks_started",
    "learn_mocks_submitted",
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class Limits:
    """Cost and size guards. 0 means no limit."""

    daily_turn_limit: int = 0  # per tenant, per UTC day, for /v1/memory/turn
    max_items_per_user: int = 0  # active memory items per user

    @classmethod
    def from_env(cls) -> "Limits":
        return cls(
            daily_turn_limit=max(0, _int_env("ECOSPHERE_DAILY_TURN_LIMIT", 0)),
            max_items_per_user=max(0, _int_env("ECOSPHERE_MAX_ITEMS_PER_USER", 0)),
        )


def _int_env(name: str, default: int) -> int:
    import os

    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


class Telemetry:
    """Thread-safe counters for usage, quotas, and /metrics."""

    def __init__(self, *, clock: Clock | None = None, limits: Limits | None = None) -> None:
        self._lock = threading.RLock()
        self._now = clock or _utc_now
        self.limits = limits or Limits()
        self._started_at = self._now()
        self._totals: Counter[str] = Counter()
        self._by_tenant: dict[str, Counter[str]] = defaultdict(Counter)
        self._by_user: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
        self._turns_by_day: dict[tuple[str, str], int] = defaultdict(int)

    # -- write ---------------------------------------------------------------

    def count(
        self,
        event: str,
        *,
        tenant_id: str | None = None,
        user_id: str | None = None,
        n: int = 1,
    ) -> None:
        with self._lock:
            self._totals[event] += n
            if tenant_id:
                self._by_tenant[tenant_id][event] += n
            if tenant_id and user_id:
                self._by_user[(tenant_id, user_id)][event] += n

    def record_turn(self, *, tenant_id: str, user_id: str | None = None) -> None:
        """One harness turn: total counters plus the per-tenant daily count."""
        day = self._now().date().isoformat()
        with self._lock:
            self.count("turns", tenant_id=tenant_id, user_id=user_id)
            self._turns_by_day[(tenant_id, day)] += 1

    # -- read ----------------------------------------------------------------

    def turns_today(self, tenant_id: str) -> int:
        day = self._now().date().isoformat()
        with self._lock:
            return self._turns_by_day.get((tenant_id, day), 0)

    def quota_exceeded(self, tenant_id: str) -> bool:
        limit = self.limits.daily_turn_limit
        return limit > 0 and self.turns_today(tenant_id) >= limit

    def snapshot(self, tenant_id: str | None = None, user_id: str | None = None) -> dict[str, int]:
        """Return counters for the whole process, one tenant, or one user."""
        with self._lock:
            if tenant_id and user_id:
                source = self._by_user.get((tenant_id, user_id))
            elif tenant_id:
                source = self._by_tenant.get(tenant_id)
            else:
                source = self._totals
            source = source or {}
            return {name: int(source.get(name, 0)) for name in COUNTERS}

    def prometheus(self) -> str:
        """Render the counters in Prometheus text exposition format."""
        with self._lock:
            totals = dict(self._totals)
            by_tenant = {tenant: dict(counter) for tenant, counter in self._by_tenant.items()}
            by_day = dict(self._turns_by_day)
            uptime = max(0.0, (self._now() - self._started_at).total_seconds())

        lines: list[str] = []
        for name in COUNTERS:
            metric = f"ecosphere_{name}_total"
            lines.append(f"# TYPE {metric} counter")
            lines.append(f"{metric} {int(totals.get(name, 0))}")

        lines.append("# TYPE ecosphere_uptime_seconds gauge")
        lines.append(f"ecosphere_uptime_seconds {uptime:.0f}")

        lines.append("# TYPE ecosphere_turns_today gauge")
        for (tenant, _day), count in sorted(by_day.items()):
            lines.append(f'ecosphere_turns_today{{tenant="{_label(tenant)}"}} {count}')

        lines.append("# TYPE ecosphere_daily_turn_limit gauge")
        lines.append(f"ecosphere_daily_turn_limit {self.limits.daily_turn_limit}")

        lines.append("# TYPE ecosphere_active_items gauge")
        for tenant, counter in sorted(by_tenant.items()):
            lines.append(
                f'ecosphere_tenant_remembers_total{{tenant="{_label(tenant)}"}} '
                f"{int(counter.get('remembers', 0))}"
            )
        return "\n".join(lines) + "\n"


def _label(value: str) -> str:
    """Escape a Prometheus label value."""
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
