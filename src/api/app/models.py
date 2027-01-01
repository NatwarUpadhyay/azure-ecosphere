"""Request, response, and storage models for Ecosphere."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MemoryType(str, Enum):
    """The four Ecosphere memory types."""

    session = "session"
    profile = "profile"
    procedure = "procedure"
    episode = "episode"


class MemoryStatus(str, Enum):
    """Lifecycle status of a memory item."""

    active = "active"
    superseded = "superseded"
    deleted = "deleted"
    expired = "expired"


class MemoryItem(BaseModel):
    """One stored memory. This is also the JSON shape written to Cosmos DB."""

    id: str
    tenant_id: str
    user_id: str
    type: MemoryType
    key: str | None = None
    content: str
    entities: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    status: MemoryStatus = MemoryStatus.active
    source_turn_id: str | None = None
    created_at: datetime
    updated_at: datetime
    last_used_at: datetime | None = None
    expires_at: datetime | None = None
    use_count: int = 0
    superseded_by: str | None = None
    review_status: str = "auto"
    content_vector: list[float] | None = None


class RememberRequest(BaseModel):
    """Body for POST /v1/memory/remember."""

    type: MemoryType
    content: str = Field(min_length=1, max_length=4000)
    key: str | None = Field(
        default=None,
        max_length=64,
        pattern=r"^[a-z0-9_.\-]+$",
        description="Slot name. A new item with the same type and key supersedes the old one.",
    )
    entities: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    ttl_days: int | None = Field(default=None, ge=1, le=3650)
    source_turn_id: str | None = None


class RecallRequest(BaseModel):
    """Body for POST /v1/memory/recall."""

    query: str = ""
    types: list[MemoryType] | None = None
    limit: int = Field(default=5, ge=1, le=50)


class RecallHit(BaseModel):
    """One recalled memory with its relevance score."""

    item: MemoryItem
    score: float


class RecallResponse(BaseModel):
    """Body for POST /v1/memory/recall responses."""

    hits: list[RecallHit]


class ForgetRequest(BaseModel):
    """Body for POST /v1/memory/forget. Pass ids, key, or everything."""

    ids: list[str] | None = None
    key: str | None = None
    everything: bool = False


class ForgetResponse(BaseModel):
    """Body for POST /v1/memory/forget responses."""

    deleted: int


class ConsolidateResponse(BaseModel):
    """Body for POST /v1/memory/consolidate responses."""

    expired: int
    merged: int
    remaining: int


class TurnRequest(BaseModel):
    """Body for POST /v1/memory/turn: one chat message through the harness."""

    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = Field(default=None, max_length=64)


class TraceStep(BaseModel):
    """One step in the harness turn trace."""

    key: str
    title: str
    detail: str
    status: str = "ok"


class TurnResponse(BaseModel):
    """Body for POST /v1/memory/turn responses."""

    session_id: str
    answer: str
    steps: list[TraceStep]
    remembered: list[MemoryItem]
    recalled: list[RecallHit]
    forgotten: int
    rejected: list[str] = Field(default_factory=list)
    limited: list[str] = Field(default_factory=list)
    answer_source: str = "deterministic"
    answer_model: str | None = None
    citations: list["KnowledgeCitation"] = Field(default_factory=list)


class KnowledgeQueryRequest(BaseModel):
    """Body for POST /v1/knowledge/query."""

    query: str = Field(min_length=1, max_length=1000)
    top: int = Field(default=3, ge=1, le=10)


class KnowledgeCitation(BaseModel):
    """One knowledge passage with its source, for grounded answers."""

    id: str
    title: str
    content: str
    score: float | None = None
    url: str | None = None


class KnowledgeQueryResponse(BaseModel):
    """Body for POST /v1/knowledge/query responses."""

    query: str
    hits: list[KnowledgeCitation]


class ReviewRequest(BaseModel):
    """Body for POST /v1/memory/review: human approval for a memory item."""

    id: str
    decision: str = Field(pattern="^(approve|reject)$")


class PurgeResponse(BaseModel):
    """Body for POST /v1/admin/purge responses."""

    purged: int
    retention_days: int


class UsageResponse(BaseModel):
    """Body for GET /v1/usage: counters and limits for this tenant and user."""

    tenant_id: str
    user_id: str
    turns_today: int
    daily_turn_limit: int
    max_items_per_user: int
    items_active: int
    counters: dict[str, int]
    tenant_counters: dict[str, int]


class ExportResponse(BaseModel):
    """Body for GET /v1/memory/export: all memories and audit events for a user."""

    tenant_id: str
    user_id: str
    exported_at: datetime
    items: list[MemoryItem]
    audit: list[dict]


class EvalScenarioResult(BaseModel):
    """Result of one golden-set scenario."""

    id: str
    competency: str
    passed: bool
    problems: list[str]


class EvalRunResponse(BaseModel):
    """Body for POST /v1/evals/run responses."""

    total: int
    passed: int
    failed: int
    accuracy: float
    accuracy_min: float
    stale_violations: int
    stale_violations_max: int
    gate: str
    results: list[EvalScenarioResult]


class ContextRequest(BaseModel):
    """Body for POST /v1/memory/context: preview the context packet for one message."""

    message: str = Field(min_length=1, max_length=4000)
    budget_tokens: int | None = Field(default=None, ge=64, le=8192)


class PlanRequest(BaseModel):
    """Body for POST /v1/cloud/plan and the plan_deployment MCP tool."""

    request: str = Field(min_length=8, max_length=4000)


class AgentRunRequest(BaseModel):
    """Body for POST /v1/agents/run: one message for the multi-agent team."""

    message: str = Field(min_length=1, max_length=4000)
    budget_tokens: int | None = Field(default=None, ge=64, le=8192)
    helper_depth: int = Field(
        default=0,
        ge=0,
        le=4,
        description="0 = no helper; 1 = the memory worker may spawn one read-only helper; 2+ is refused.",
    )


class ToolCheckRequest(BaseModel):
    """Body for POST /v1/agents/tools/check: may this agent call this tool?"""

    agent: str = Field(min_length=1, max_length=40)
    tool: str = Field(min_length=1, max_length=60)


class PlanApprovalRequest(BaseModel):
    """Body for POST /v1/cloud/plan/approve."""

    plan_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    approver: str = Field(min_length=1, max_length=80)
    decision: str = Field(pattern=r"^(approve|reject)$")
    reason: str = Field(default="", max_length=500)


class VCCritiqueRequest(BaseModel):
    """Body for POST /v1/vc/critique: run the 50 VC critic agents."""

    focus: str = Field(default="", max_length=200, description="Optional text; matching critics get a weight boost.")


class ArchReviewRequest(BaseModel):
    """Body for POST /v1/arch/review: run the 60 architecture reviewer agents."""

    focus: str = Field(default="", max_length=200, description="Optional text; matching agents get a weight boost.")


class FeatureRunRequest(BaseModel):
    """Body for POST /v1/vc/features/{feature_id}/run."""

    inputs: dict = Field(default_factory=dict, description="Feature inputs. Every feature has honest defaults.")


class LearnLabRunRequest(BaseModel):
    """Body for POST /v1/learn/labs/{lab_id}/run."""

    answer: str = Field(default="", max_length=80, description="Option id for a design drill; ignored by a hands-on lab.")
    answers: dict[str, str] = Field(
        default_factory=dict, max_length=50, description="Question id to option id map for a case-study lab."
    )


class LearnMockSubmitRequest(BaseModel):
    """Body for POST /v1/learn/mock/{mock_id}/submit."""

    answers: dict[str, str] = Field(
        default_factory=dict, max_length=50, description="Question id to option id map for the timed mock."
    )


class LearnSimulateRequest(BaseModel):
    """Body for POST /v1/learn/simulate."""

    scenario: str = Field(default="startup-pilot", max_length=40)
    setup: dict[str, Any] = Field(default_factory=dict, description="Optional setup fields that override the scenario.")


class WebhookCreateRequest(BaseModel):
    """Body for POST /v1/webhooks: register a signed webhook receiver."""

    url: str = Field(min_length=8, max_length=2048)
    events: list[str] = Field(min_length=1, max_length=8)


class AgentTokenRequest(BaseModel):
    """Body for POST /v1/agents/identity/token: issue a local agent token."""

    agent: str = Field(min_length=1, max_length=40)
    ttl_seconds: int | None = Field(default=None, ge=1, le=3600)


class AgentTokenVerifyRequest(BaseModel):
    """Body for POST /v1/agents/identity/verify."""

    token: str = Field(min_length=1, max_length=4096)


TurnResponse.model_rebuild()
