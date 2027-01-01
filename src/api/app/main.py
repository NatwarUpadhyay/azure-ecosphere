"""HTTP API for Ecosphere memory.

Endpoints:
- GET  /healthz
- POST /v1/memory/turn        one chat message through the harness (extract, remember, recall, answer)
- POST /v1/memory/remember
- POST /v1/memory/recall
- POST /v1/memory/forget
- GET  /v1/memory/items
- GET  /v1/memory/audit
- GET  /v1/memory/audit/verify  verify the audit hash chain for this tenant and user
- POST /v1/memory/context     context packet preview: what enters the model window (no model call)
- GET  /v1/agents/team       multi-agent roster, handoff protocol, hop limit, tool policy
- POST /v1/agents/run        one message through the bounded multi-agent team
- GET  /v1/agents/runs       recent agent run checkpoints for this user
- POST /v1/agents/runs/{id}/resume  resume a saved run or return its saved result
- POST /v1/agents/tools/check  check one agent-to-tool call against its allow-list
- GET  /v1/memory/export      all memories and audit events for one user
- POST /v1/memory/consolidate
- POST /v1/memory/review      human approve/reject for a memory item
- POST /v1/knowledge/query    knowledge passages with citations (Azure AI Search)
- POST /v1/admin/purge        hard-delete inactive items past retention (admin token)
- GET  /v1/usage              counters and limits for this tenant and user
- GET  /metrics               Prometheus text metrics
- POST /v1/cloud/plan        plain-English requirement to a deployment plan (no deploy)
- POST /v1/cloud/plan/approve  record an approval or rejection (second user, audited)
- GET  /v1/vc/swarm         the 50 VC critic agents and their demand map
- POST /v1/vc/critique      run all 50 critics and rank the 50 demanded features
- GET  /v1/vc/features      the 50 runnable founder features (V01-V50)
- POST /v1/vc/features/{id}/run  run one founder feature
- GET  /v1/arch/swarm        the 60 architecture reviewer agents and the A01-A30 demand map
- POST /v1/arch/review       run all 60 architecture agents and rank the demands
- GET  /v1/learn             learning labs, exam tracks, mock summary, simulator scenarios, and cost assumptions
- GET  /v1/learn/progress    weak areas, pass counts, and the next lab from local lab results
- POST /v1/learn/labs/{id}/run  check a hands-on lab or grade a drill or case study
- POST /v1/learn/mock/start  start the timed AZ-305 mock scenario
- POST /v1/learn/mock/{id}/submit  grade the timed mock: checks, score, elapsed time
- POST /v1/learn/simulate    review a setup: findings, better alternatives, modeled cost, sales summary
- POST /v1/agents/run/stream  SSE trace for a team run (run.started, agent.step, run.completed)
- GET  /v1/agents/identities per-agent identity manifest (local blueprint ids)
- POST /v1/agents/identity/token  issue a local signed agent token
- POST /v1/agents/identity/verify verify a local signed agent token
- GET  /.well-known/agent-card.json  A2A agent card
- POST /a2a                  A2A JSON-RPC: message/send, message/stream, tasks/get
- POST /v1/webhooks          register a signed webhook receiver
- GET  /v1/webhooks          list webhook receivers (never the secret)
- DELETE /v1/webhooks/{id}   remove a webhook receiver
- POST /v1/webhooks/{id}/test send a signed webhook.test delivery
- GET  /v1/observability/genai OTLP/HTTP JSON trace payload from local runs
- POST /v1/observability/export export OTLP JSON, or return local-only status
- POST /v1/evals/run
- POST /mcp                   Model Context Protocol (MCP) tools for AI tools

Identity: tenant and user ids come from the X-Ecosphere-Tenant and
X-Ecosphere-User headers. In Azure the API gateway injects them from a
validated token, so the API never trusts body fields for identity. Local
mode gets them from the console or curl.
"""

from __future__ import annotations

import asyncio
import hmac
import json
import os
import queue
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .a2a import (
    A2A_CAVEAT,
    agent_card,
    artifact_event,
    context_id_for,
    extract_message,
    jsonrpc_error,
    status_event,
    task_from_result,
    working_task,
)
from .agent_identity import AgentIdentityError, AgentIdentityService
from .answer import build_model_client
from .checkpoints import CheckpointNotFound, build_checkpoint_store
from .config import Settings
from .embeddings import build_embedding_client
from .evals import run_golden_set
from .founder_os import FeatureNotFound, feature_catalog, run_feature
from .harness import run_turn
from .idempotency import IdempotencyMiddleware
from .knowledge import build_knowledge_client
from .learn import (
    LearnLabInputError,
    LearnLabNotFound,
    LearnMockNotFound,
    LearnScenarioNotFound,
    lab_progress,
    learn_catalog,
    run_lab,
    run_simulation,
    start_mock,
    submit_mock,
)
from .mcp import handle_message
from .otel import OTEL_CAVEAT, TraceStore, export_otlp
from .webhooks import (
    EVENTS as WEBHOOK_EVENTS,
    WEBHOOK_CAVEAT,
    WebhookError,
    WebhookRegistry,
)
from .orchestrator import (
    SubAgentDepthError,
    ToolNotAllowedError,
    check_agent_tool,
    list_runs,
    resume_team,
    run_team,
    team_roster,
)
from .planner import PlanRequestError
from .models import (
    AgentRunRequest,
    AgentTokenRequest,
    AgentTokenVerifyRequest,
    ArchReviewRequest,
    FeatureRunRequest,
    LearnLabRunRequest,
    LearnMockSubmitRequest,
    LearnSimulateRequest,
    VCCritiqueRequest,
    ToolCheckRequest,
    ConsolidateResponse,
    ContextRequest,
    EvalRunResponse,
    ExportResponse,
    ForgetRequest,
    ForgetResponse,
    KnowledgeCitation,
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    MemoryItem,
    PlanApprovalRequest,
    PlanRequest,
    PurgeResponse,
    RecallRequest,
    RecallResponse,
    RememberRequest,
    ReviewRequest,
    TurnRequest,
    TurnResponse,
    UsageResponse,
    WebhookCreateRequest,
)
from .service import (
    InvalidMemoryRequest,
    MemoryService,
    QuotaExceededError,
    SensitiveContentError,
)
from .store import InMemoryStore
from .store_cosmos import CosmosMemoryStore
from .telemetry import Limits, Telemetry
from .arch_swarm import run_review as run_arch_review
from .arch_swarm import swarm_roster as arch_swarm_roster
from .vc_swarm import run_swarm, swarm_roster

VERSION = "2.0.0"
CONSOLE_DIR = Path(__file__).parent / "console"

# Content Security Policy for the console. The React bundle is built with Vite
# into CONSOLE_DIR, so every script, style, and image is same-origin: no CDN,
# no inline script, no inline style, no third-party request.
CONSOLE_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}
EVALS_DIR = Path(os.getenv("ECOSPHERE_EVALS_DIR") or Path(__file__).resolve().parents[3] / "evals")


def build_store(settings: Settings):
    """Create the configured memory store."""
    if settings.store == "cosmos":
        return CosmosMemoryStore(
            settings.cosmos_endpoint,
            settings.cosmos_database,
            settings.cosmos_container,
        )
    if settings.store != "memory":
        raise ValueError(f"Unknown ECOSPHERE_STORE value: {settings.store}")
    return InMemoryStore()


def create_app(service: MemoryService | None = None, settings: Settings | None = None) -> FastAPI:
    """Application factory. Tests pass a service with a fake clock."""
    settings = settings or Settings.from_env()
    embedder = build_embedding_client(settings)
    knowledge = build_knowledge_client(settings)
    if service is None:
        limits = Limits(
            daily_turn_limit=settings.daily_turn_limit,
            max_items_per_user=settings.max_items_per_user,
        )
        memory = MemoryService(
            build_store(settings),
            telemetry=Telemetry(limits=limits),
            embedder=embedder,
        )
    else:
        memory = service
    telemetry = memory.telemetry
    checkpoints = build_checkpoint_store(settings.checkpoint_dir)
    traces = TraceStore()
    webhooks = WebhookRegistry(timeout=3.0)
    identities = AgentIdentityService(
        settings.agent_token_secret or None,
        entra_tenant_id=settings.entra_tenant_id,
        blueprint_app_id=settings.entra_blueprint_app_id,
        default_ttl_seconds=settings.agent_token_ttl_seconds,
    )

    app = FastAPI(
        title="Ecosphere Memory API",
        version=VERSION,
        description="Governed memory for Azure AI agents.",
    )
    app.state.service = memory
    app.state.settings = settings
    app.state.checkpoints = checkpoints
    app.state.traces = traces
    app.state.webhooks = webhooks
    app.state.agent_identities = identities
    app.add_middleware(IdempotencyMiddleware, telemetry=telemetry)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        """Add hardening headers. CSP applies to the console page only, so
        generated API docs at /docs keep working."""
        response = await call_next(request)
        for key, value in SECURITY_HEADERS.items():
            response.headers.setdefault(key, value)
        path = request.url.path
        if path == "/" or path.startswith("/console"):
            response.headers.setdefault("Content-Security-Policy", CONSOLE_CSP)
            if path == "/":
                response.headers.setdefault("Cache-Control", "no-cache")
        return response

    model = build_model_client(settings)
    app.state.model = model
    app.state.knowledge = knowledge
    answer_mode = "model" if model is not None else "deterministic"
    embedding_mode = "model" if embedder is not None else "local"

    def dispatch_event(tenant: str, user: str, event: str, data: dict) -> list[dict]:
        """Best-effort signed webhook delivery; never breaks the API action."""
        try:
            deliveries = webhooks.dispatch(tenant_id=tenant, user_id=user, event=event, data=data)
        except Exception:
            return []
        for row in deliveries:
            key = "webhook_deliveries" if row.get("ok") else "webhook_failures"
            telemetry.count(key, tenant_id=tenant, user_id=user)
        return deliveries

    def execute_team(
        tenant: str,
        user: str,
        message: str,
        *,
        budget_tokens: int | None = None,
        helper_depth: int = 0,
        run_id: str | None = None,
        on_step=None,
    ) -> dict:
        """Run the team, record a local GenAI trace, and fire signed webhooks."""
        result = run_team(
            memory,
            tenant_id=tenant,
            user_id=user,
            message=message,
            model=app.state.model,
            knowledge=app.state.knowledge,
            budget_tokens=budget_tokens,
            helper_depth=helper_depth,
            checkpoints=checkpoints,
            run_id=run_id,
            on_step=on_step,
        )
        traces.record(tenant_id=tenant, user_id=user, result=result)
        dispatch_event(
            tenant,
            user,
            "agents.run",
            {
                "run_id": result["run_id"],
                "route": result["route"],
                "answer_source": result["answer_source"],
                "hops": result["hops"],
                "audit_chain_valid": result["audit_chain_valid"],
            },
        )
        return result

    def sse(event: dict) -> str:
        return f"event: {event['event']}\ndata: {json.dumps(event, default=str)}\n\n"

    def tenant_id(
        x_ecosphere_tenant: str = Header(..., alias="X-Ecosphere-Tenant"),
    ) -> str:
        value = x_ecosphere_tenant.strip()
        if not value:
            raise HTTPException(status_code=400, detail="X-Ecosphere-Tenant is required")
        return value

    def user_id(
        x_ecosphere_user: str = Header(..., alias="X-Ecosphere-User"),
    ) -> str:
        value = x_ecosphere_user.strip()
        if not value:
            raise HTTPException(status_code=400, detail="X-Ecosphere-User is required")
        return value

    @app.get("/healthz")
    def healthz() -> dict:
        return {
            "status": "ok",
            "service": "ecosphere-memory-api",
            "version": VERSION,
            "store": settings.store,
            "answer_mode": answer_mode,
            "embedding_mode": embedding_mode,
            "knowledge": "on" if knowledge is not None else "off",
            "checkpoints": "file" if settings.checkpoint_dir else "memory",
            "mcp": "/mcp",
            "a2a": "/a2a",
            "a2a_card": "/.well-known/agent-card.json",
            "otel": "otlp-http" if settings.otel_endpoint else "local",
            "agent_identity": identities.mode,
            "idempotency": "Idempotency-Key header",
            "webhooks": "signed local delivery",
            "limits": {
                "daily_turn_limit": telemetry.limits.daily_turn_limit,
                "max_items_per_user": telemetry.limits.max_items_per_user,
            },
        }

    @app.post("/v1/memory/remember", response_model=MemoryItem, status_code=201)
    def remember(
        request: RememberRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> MemoryItem:
        try:
            return memory.remember(
                tenant_id=tenant,
                user_id=user,
                type=request.type,
                content=request.content,
                key=request.key,
                entities=request.entities,
                confidence=request.confidence,
                ttl_days=request.ttl_days,
                source_turn_id=request.source_turn_id,
            )
        except SensitiveContentError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except QuotaExceededError as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc
        except InvalidMemoryRequest as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/v1/memory/recall", response_model=RecallResponse)
    def recall(
        request: RecallRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> RecallResponse:
        hits = memory.recall(
            tenant_id=tenant,
            user_id=user,
            query=request.query,
            types=request.types,
            limit=request.limit,
        )
        return RecallResponse(hits=hits)

    @app.post("/v1/memory/forget", response_model=ForgetResponse)
    def forget(
        request: ForgetRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> ForgetResponse:
        try:
            deleted = memory.forget(
                tenant_id=tenant,
                user_id=user,
                ids=request.ids,
                key=request.key,
                everything=request.everything,
            )
        except InvalidMemoryRequest as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return ForgetResponse(deleted=deleted)

    @app.post("/v1/memory/turn", response_model=TurnResponse)
    def turn(
        request: TurnRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> TurnResponse:
        if telemetry.quota_exceeded(tenant):
            memory.audit.record(
                "memory.turn.quota_exceeded",
                tenant_id=tenant,
                user_id=user,
                limit=telemetry.limits.daily_turn_limit,
            )
            telemetry.count("quota_rejections", tenant_id=tenant, user_id=user)
            raise HTTPException(
                status_code=429,
                detail=(
                    "daily turn limit reached for this tenant "
                    f"({telemetry.limits.daily_turn_limit} per UTC day)"
                ),
            )
        try:
            result = run_turn(
                memory,
                tenant_id=tenant,
                user_id=user,
                message=request.message,
                session_id=request.session_id,
                model=model,
                knowledge=app.state.knowledge,
            )
        except InvalidMemoryRequest as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        telemetry.record_turn(tenant_id=tenant, user_id=user)
        if result["answer_source"] == "model":
            telemetry.count("model_answers", tenant_id=tenant, user_id=user)
        elif result["answer_source"] == "model_fallback":
            telemetry.count("model_fallbacks", tenant_id=tenant, user_id=user)
        return TurnResponse(**result)

    @app.get("/v1/memory/items", response_model=list[MemoryItem])
    def items(
        include_inactive: bool = Query(default=False),
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> list[MemoryItem]:
        return memory.list_items(
            tenant_id=tenant,
            user_id=user,
            include_inactive=include_inactive,
        )

    @app.get("/v1/memory/audit")
    def audit(
        limit: int = Query(default=50, ge=1, le=500),
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> list[dict]:
        return memory.audit.recent(tenant_id=tenant, user_id=user, limit=limit)

    @app.get("/v1/memory/audit/verify")
    def audit_verify(
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Verify the audit hash chain recorded for this tenant and user."""
        return memory.audit.verify(tenant_id=tenant, user_id=user)

    @app.post("/v1/memory/context")
    def memory_context(
        body: ContextRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Preview the context packet for one message. No model call, no memory write."""
        try:
            return memory.preview_context(
                tenant_id=tenant,
                user_id=user,
                message=body.message,
                knowledge=app.state.knowledge,
                budget_tokens=body.budget_tokens,
            )
        except SensitiveContentError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except InvalidMemoryRequest as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/v1/agents/team")
    def agents_team() -> dict:
        """Return the multi-agent roster and handoff protocol."""
        return team_roster()

    @app.post("/v1/agents/run")
    def agents_run(
        body: AgentRunRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Run the bounded multi-agent team on one message. No agent deploys anything."""
        try:
            return execute_team(
                tenant,
                user,
                body.message,
                budget_tokens=body.budget_tokens,
                helper_depth=body.helper_depth,
            )
        except (InvalidMemoryRequest, SubAgentDepthError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except SensitiveContentError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/v1/agents/run/stream")
    async def agents_run_stream(
        body: AgentRunRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> StreamingResponse:
        """Stream one team run as Server-Sent Events while it executes."""
        run_id = "run_" + uuid.uuid4().hex[:12]
        events: queue.Queue = queue.Queue()

        def on_step(step: dict, rid: str) -> None:
            events.put(
                (
                    "step",
                    {
                        "event": "agent.step",
                        "run_id": rid,
                        "agent": step["agent"],
                        "name": step["name"],
                        "status": step["status"],
                        "detail": step["detail"],
                        "handoff_to": step.get("handoff_to"),
                    },
                )
            )

        def worker() -> None:
            try:
                result = execute_team(
                    tenant,
                    user,
                    body.message,
                    budget_tokens=body.budget_tokens,
                    helper_depth=body.helper_depth,
                    run_id=run_id,
                    on_step=on_step,
                )
                events.put(("done", result))
            except Exception as exc:  # the stream reports the failure as an event
                events.put(("error", {"detail": str(exc), "type": type(exc).__name__}))
            finally:
                events.put(("end", None))

        threading.Thread(target=worker, daemon=True, name="ecosphere-sse").start()

        async def event_stream():
            yield sse({"event": "run.started", "run_id": run_id, "max_hops": 5})
            while True:
                kind, payload = await asyncio.to_thread(events.get)
                if kind == "end":
                    break
                if kind == "step":
                    yield sse(payload)
                elif kind == "done":
                    yield sse({"event": "run.completed", "run_id": run_id, "result": payload})
                elif kind == "error":
                    yield sse({"event": "run.error", "run_id": run_id, "detail": payload["detail"]})

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.get("/v1/agents/runs")
    def agents_runs(
        limit: int = Query(default=10, ge=1, le=50),
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """List recent run checkpoints for this tenant and user (newest first)."""
        return {
            "runs": list_runs(checkpoints, tenant_id=tenant, user_id=user, limit=limit),
            "checkpoint_store": "file" if settings.checkpoint_dir else "memory",
        }

    @app.post("/v1/agents/runs/{run_id}/resume")
    def agents_resume(
        run_id: str,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Resume an interrupted run from its last hop, or return a completed run."""
        try:
            return resume_team(
                memory,
                checkpoints,
                tenant_id=tenant,
                user_id=user,
                run_id=run_id,
                model=app.state.model,
                knowledge=app.state.knowledge,
            )
        except CheckpointNotFound as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except SubAgentDepthError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/v1/agents/tools/check")
    def agents_tool_check(
        body: ToolCheckRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Report whether an agent may call a tool. A denied call is audited."""
        try:
            return check_agent_tool(
                memory,
                tenant_id=tenant,
                user_id=user,
                agent=body.agent,
                tool=body.tool,
            )
        except (InvalidMemoryRequest, ToolNotAllowedError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/v1/cloud/plan")
    def cloud_plan(
        body: PlanRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Turn a plain-English requirement into a deployment plan. Never deploys."""
        try:
            result = memory.plan_cloud(tenant_id=tenant, user_id=user, request=body.request)
        except (SensitiveContentError, PlanRequestError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        dispatch_event(
            tenant,
            user,
            "cloud.plan.created",
            {"plan_hash": result.get("plan_hash"), "region": result.get("region")},
        )
        return result

    @app.post("/v1/cloud/plan/approve")
    def cloud_plan_approve(
        body: PlanApprovalRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Record an approval or rejection for a plan hash. The approver must be a second user."""
        try:
            result = memory.approve_plan(
                tenant_id=tenant,
                user_id=user,
                plan_hash=body.plan_hash,
                approver=body.approver,
                decision=body.decision,
                reason=body.reason,
            )
        except InvalidMemoryRequest as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        dispatch_event(
            tenant,
            user,
            "cloud.plan.approved",
            {"plan_hash": body.plan_hash, "decision": body.decision, "approver": body.approver},
        )
        return result

    @app.get("/v1/memory/export", response_model=ExportResponse)
    def export(
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> ExportResponse:
        """Return every memory item and audit event for this user (data access / portability)."""
        items = memory.list_items(tenant_id=tenant, user_id=user, include_inactive=True)
        events = memory.audit.recent(tenant_id=tenant, user_id=user, limit=500)
        memory.audit.record("memory.export", tenant_id=tenant, user_id=user, items=len(items))
        telemetry.count("exports", tenant_id=tenant, user_id=user)
        return ExportResponse(
            tenant_id=tenant,
            user_id=user,
            exported_at=datetime.now(timezone.utc),
            items=items,
            audit=events,
        )

    @app.get("/v1/usage", response_model=UsageResponse)
    def usage(
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> UsageResponse:
        """Return counters and limits for this tenant and user."""
        return UsageResponse(
            tenant_id=tenant,
            user_id=user,
            turns_today=telemetry.turns_today(tenant),
            daily_turn_limit=telemetry.limits.daily_turn_limit,
            max_items_per_user=telemetry.limits.max_items_per_user,
            items_active=len(memory.list_items(tenant_id=tenant, user_id=user)),
            counters=telemetry.snapshot(tenant, user),
            tenant_counters=telemetry.snapshot(tenant),
        )

    @app.get("/metrics", response_class=PlainTextResponse)
    def metrics() -> PlainTextResponse:
        """Prometheus text metrics for scraping (protect this path at the gateway)."""
        return PlainTextResponse(
            telemetry.prometheus(),
            media_type="text/plain; version=0.0.4; charset=utf-8",
        )

    @app.post("/v1/memory/consolidate", response_model=ConsolidateResponse)
    def consolidate(
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> ConsolidateResponse:
        stats = memory.consolidate(tenant_id=tenant, user_id=user)
        return ConsolidateResponse(**stats)

    @app.post("/v1/memory/review", response_model=MemoryItem)
    def review(
        request: ReviewRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> MemoryItem:
        """Approve or reject a memory item (human approval for procedures)."""
        try:
            return memory.review(
                tenant_id=tenant,
                user_id=user,
                item_id=request.id,
                decision=request.decision,
            )
        except InvalidMemoryRequest as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/v1/knowledge/query", response_model=KnowledgeQueryResponse)
    def knowledge_query(
        request: KnowledgeQueryRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> KnowledgeQueryResponse:
        """Retrieve knowledge passages with citations from Azure AI Search."""
        knowledge_client = app.state.knowledge
        if knowledge_client is None:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Knowledge retrieval is off. Set ECOSPHERE_KNOWLEDGE_ENDPOINT and "
                    "ECOSPHERE_KNOWLEDGE_INDEX to enable it."
                ),
            )
        try:
            rows = knowledge_client.search(request.query, top=request.top)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        telemetry.count("knowledge_queries", tenant_id=tenant, user_id=user)
        return KnowledgeQueryResponse(
            query=request.query,
            hits=[KnowledgeCitation(**row) for row in rows],
        )

    @app.post("/v1/admin/purge", response_model=PurgeResponse)
    def admin_purge(
        tenant_id_filter: str | None = Query(default=None, alias="tenant_id"),
        retention_days: int | None = Query(default=None, ge=0, le=3650),
        x_ecosphere_admin_token: str | None = Header(
            default=None, alias="X-Ecosphere-Admin-Token"
        ),
    ) -> PurgeResponse:
        """Hard-delete inactive items older than the retention window.

        Requires ECOSPHERE_ADMIN_TOKEN in the environment and the same value in
        the X-Ecosphere-Admin-Token header. Disabled (503) when no token is set.
        """
        if not settings.admin_token:
            raise HTTPException(
                status_code=503,
                detail="Admin purge is disabled. Set ECOSPHERE_ADMIN_TOKEN to enable it.",
            )
        if not x_ecosphere_admin_token or not hmac.compare_digest(
            x_ecosphere_admin_token, settings.admin_token
        ):
            raise HTTPException(status_code=401, detail="Invalid admin token")
        days = settings.purge_retention_days if retention_days is None else retention_days
        purged = memory.purge(tenant_id=tenant_id_filter, retention_days=days)
        return PurgeResponse(purged=purged, retention_days=days)

    @app.post("/mcp")
    async def mcp_endpoint(
        request: Request,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> Response:
        """Model Context Protocol endpoint (Streamable HTTP, JSON responses)."""
        try:
            payload = await request.json()
        except Exception:
            return JSONResponse(
                status_code=400,
                content={
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": "Parse error"},
                },
            )
        status, body = handle_message(
            payload,
            service=memory,
            tenant_id=tenant,
            user_id=user,
            version=VERSION,
            knowledge=app.state.knowledge,
        )
        if (
            isinstance(payload, dict)
            and payload.get("method") == "tools/call"
            and body is not None
            and "result" in body
        ):
            telemetry.count("mcp_calls", tenant_id=tenant, user_id=user)
            params = payload.get("params")
            if (
                isinstance(params, dict)
                and params.get("name") == "query_knowledge"
                and isinstance(body.get("result"), dict)
                and not body["result"].get("isError")
            ):
                telemetry.count("knowledge_queries", tenant_id=tenant, user_id=user)
        if body is None:
            return Response(status_code=status)
        return JSONResponse(status_code=status, content=body)

    def feature_context(tenant: str, user: str) -> dict:
        """Local product state passed to the VC swarm and every founder feature."""
        return {
            "service": memory,
            "tenant_id": tenant,
            "user_id": user,
            "settings": settings,
            "model": app.state.model,
            "knowledge": app.state.knowledge,
            "checkpoints": checkpoints,
            "evals_dir": EVALS_DIR,
            "version": VERSION,
            "routes": sorted(app.openapi().get("paths", {}).keys()),
        }

    @app.get("/v1/vc/swarm")
    def vc_swarm() -> dict:
        """Return the 50 VC critic agents and the feature demand map."""
        return swarm_roster()

    @app.post("/v1/vc/critique")
    def vc_critique(
        body: VCCritiqueRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Run all 50 critics on current product state and rank the 50 demanded features."""
        return run_swarm(feature_context(tenant, user), focus=body.focus)

    @app.get("/v1/vc/features")
    def vc_features() -> dict:
        """Return the 50 runnable founder features."""
        return {
            "version": VERSION,
            "features": feature_catalog(),
            "total": len(feature_catalog()),
        }

    @app.post("/v1/vc/features/{feature_id}/run")
    def vc_feature_run(
        feature_id: str,
        body: FeatureRunRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Run one founder feature and return its structured result."""
        try:
            return run_feature(feature_id, feature_context(tenant, user), body.inputs)
        except FeatureNotFound as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except SensitiveContentError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except QuotaExceededError as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc
        except InvalidMemoryRequest as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/v1/arch/swarm")
    def arch_swarm() -> dict:
        """Return the 60 architecture reviewer agents and the A01-A30 demand catalog."""
        return arch_swarm_roster()

    @app.post("/v1/arch/review")
    def arch_review(
        body: ArchReviewRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Run all 60 architecture agents on current product state and rank the demands."""
        result = run_arch_review(feature_context(tenant, user), focus=body.focus)
        dispatch_event(
            tenant,
            user,
            "arch.swarm.run",
            {"run_id": result["run_id"], "top_demand": result["top_demands"][0]},
        )
        return result

    @app.get("/v1/learn")
    def learn_catalog_route() -> dict:
        """Return the learning labs, exam tracks, simulator scenarios, and cost assumptions."""
        return learn_catalog()

    @app.get("/v1/learn/progress")
    def learn_progress_route(
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Return the weak-area tracker for this user from local lab results."""
        return lab_progress(feature_context(tenant, user))

    @app.post("/v1/learn/labs/{lab_id}/run")
    def learn_lab_run(
        lab_id: str,
        body: LearnLabRunRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Check a hands-on lab against local state, or grade a design drill or case study."""
        try:
            return run_lab(feature_context(tenant, user), lab_id, answer=body.answer, answers=body.answers)
        except LearnLabNotFound as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except LearnLabInputError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/v1/learn/mock/start")
    def learn_mock_start(
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Start the timed AZ-305 mock scenario. The server records the start time."""
        return start_mock(feature_context(tenant, user))

    @app.post("/v1/learn/mock/{mock_id}/submit")
    def learn_mock_submit(
        mock_id: str,
        body: LearnMockSubmitRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Grade the timed mock: checks, score, elapsed time, and a timeout flag."""
        try:
            return submit_mock(feature_context(tenant, user), mock_id, body.answers)
        except LearnMockNotFound as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except LearnLabInputError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/v1/learn/simulate")
    def learn_simulate(
        body: LearnSimulateRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Review a setup for findings, better alternatives, and modeled cost. Not a quote."""
        try:
            return run_simulation(feature_context(tenant, user), scenario_id=body.scenario, overrides=body.setup)
        except LearnScenarioNotFound as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    # -- A2A interoperability -------------------------------------------------

    @app.get("/.well-known/agent-card.json")
    def a2a_agent_card() -> dict:
        """Public A2A agent card for this team."""
        return agent_card(base_url=settings.public_url, version=VERSION)

    @app.post("/a2a")
    async def a2a_endpoint(
        request: Request,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> Response:
        """A2A-shaped JSON-RPC endpoint: message/send, message/stream, tasks/get."""
        try:
            payload = await request.json()
        except Exception:
            return JSONResponse(status_code=400, content=jsonrpc_error(None, -32700, "Parse error"))
        if not isinstance(payload, dict) or payload.get("jsonrpc") != "2.0" or "method" not in payload:
            return JSONResponse(
                status_code=400,
                content=jsonrpc_error(payload.get("id") if isinstance(payload, dict) else None, -32600, "Invalid Request"),
            )
        request_id = payload.get("id")
        method = payload.get("method")
        params = payload.get("params")
        telemetry.count("a2a_messages", tenant_id=tenant, user_id=user)

        if method == "message/send":
            try:
                text, _message_id = extract_message(params)
            except ValueError as exc:
                return JSONResponse(content=jsonrpc_error(request_id, -32602, str(exc)))
            context_id = context_id_for(tenant_id=tenant, user_id=user, message=text)
            try:
                result = execute_team(tenant, user, text)
            except (InvalidMemoryRequest, SensitiveContentError, SubAgentDepthError) as exc:
                return JSONResponse(
                    content={
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "result": {
                            "kind": "task",
                            "id": "task_" + uuid.uuid4().hex[:12],
                            "contextId": context_id,
                            "status": {
                                "state": "failed",
                                "message": {"kind": "message", "role": "agent", "parts": [{"kind": "text", "text": str(exc)}]},
                            },
                        },
                    }
                )
            return JSONResponse(content={"jsonrpc": "2.0", "id": request_id, "result": task_from_result(result, context_id=context_id)})

        if method == "message/stream":
            try:
                text, _message_id = extract_message(params)
            except ValueError as exc:
                return JSONResponse(content=jsonrpc_error(request_id, -32602, str(exc)))
            context_id = context_id_for(tenant_id=tenant, user_id=user, message=text)
            run_id = "run_" + uuid.uuid4().hex[:12]
            events: queue.Queue = queue.Queue()

            def on_step(step: dict, rid: str) -> None:
                events.put(("step", step))

            def worker() -> None:
                try:
                    result = execute_team(tenant, user, text, run_id=run_id, on_step=on_step)
                    events.put(("done", result))
                except Exception as exc:
                    events.put(("error", {"detail": str(exc)}))
                finally:
                    events.put(("end", None))

            threading.Thread(target=worker, daemon=True, name="ecosphere-a2a").start()

            def rpc_event(result_event: dict) -> str:
                return "data: " + json.dumps(
                    {"jsonrpc": "2.0", "id": request_id, "result": result_event}, default=str
                ) + "\n\n"

            async def event_stream():
                yield rpc_event(
                    status_event(run_id, context_id=context_id, state="working", text="Run started.", final=False)
                )
                while True:
                    kind, item = await asyncio.to_thread(events.get)
                    if kind == "end":
                        break
                    if kind == "step":
                        yield rpc_event(
                            status_event(
                                run_id,
                                context_id=context_id,
                                state="working",
                                text=f"{item['name']}: {item['detail']}",
                                final=False,
                            )
                        )
                    elif kind == "done":
                        yield rpc_event(
                            artifact_event(run_id, context_id=context_id, answer=str(item.get("answer", "")))
                        )
                        yield rpc_event(
                            status_event(
                                run_id,
                                context_id=context_id,
                                state="completed",
                                text=str(item.get("answer", "")),
                                final=True,
                            )
                        )
                    elif kind == "error":
                        yield rpc_event(
                            status_event(
                                run_id,
                                context_id=context_id,
                                state="failed",
                                text=item["detail"],
                                final=True,
                            )
                        )

            return StreamingResponse(
                event_stream(),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )

        if method == "tasks/get":
            task_id = params.get("id") if isinstance(params, dict) else None
            if not isinstance(task_id, str) or not task_id:
                return JSONResponse(content=jsonrpc_error(request_id, -32602, "params.id is required."))
            checkpoint = checkpoints.load(run_id=task_id, tenant_id=tenant, user_id=user)
            if checkpoint is None:
                return JSONResponse(content=jsonrpc_error(request_id, -32001, "Task not found."))
            context_id = context_id_for(
                tenant_id=tenant, user_id=user, message=str(checkpoint.get("message", ""))
            )
            if checkpoint.get("status") == "complete" and checkpoint.get("result"):
                task = task_from_result(checkpoint["result"], context_id=context_id)
            else:
                task = working_task(task_id, context_id=context_id, detail="Run is still in progress.")
            return JSONResponse(content={"jsonrpc": "2.0", "id": request_id, "result": task})

        return JSONResponse(content=jsonrpc_error(request_id, -32601, f"Method not found: {method}"))

    # -- Per-agent identity tokens -------------------------------------------

    @app.get("/v1/agents/identities")
    def agents_identities(
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Per-agent identity manifest for this tenant (local blueprint ids)."""
        return identities.identities(tenant)

    @app.post("/v1/agents/identity/token")
    def agent_identity_token(
        body: AgentTokenRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Issue a short-lived locally signed token for one team agent."""
        try:
            result = identities.issue(
                tenant_id=tenant, user_id=user, agent=body.agent, ttl_seconds=body.ttl_seconds
            )
        except AgentIdentityError as exc:
            status = 404 if "Unknown" in str(exc) else 400
            raise HTTPException(status_code=status, detail=str(exc)) from exc
        telemetry.count("agent_tokens_issued", tenant_id=tenant, user_id=user)
        return result

    @app.post("/v1/agents/identity/verify")
    def agent_identity_verify(
        body: AgentTokenVerifyRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Verify a local agent token for this tenant and user."""
        return identities.verify(body.token, tenant_id=tenant, user_id=user)

    # -- Signed webhooks -----------------------------------------------------

    @app.post("/v1/webhooks", status_code=201)
    def create_webhook(
        body: WebhookCreateRequest,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Register a signed webhook receiver. The secret is returned once."""
        try:
            return webhooks.register(tenant_id=tenant, user_id=user, url=body.url, events=body.events)
        except WebhookError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/v1/webhooks")
    def list_webhooks(
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        return {
            "webhooks": webhooks.list(tenant_id=tenant, user_id=user),
            "events": list(WEBHOOK_EVENTS),
            "caveat": WEBHOOK_CAVEAT,
        }

    @app.delete("/v1/webhooks/{webhook_id}")
    def delete_webhook(
        webhook_id: str,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        if not webhooks.delete(tenant_id=tenant, user_id=user, webhook_id=webhook_id):
            raise HTTPException(status_code=404, detail="Webhook not found.")
        return {"deleted": True, "id": webhook_id}

    @app.post("/v1/webhooks/{webhook_id}/test")
    def test_webhook(
        webhook_id: str,
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        row = webhooks.get(tenant_id=tenant, user_id=user, webhook_id=webhook_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Webhook not found.")
        result = webhooks.deliver(
            row, "webhook.test", {"message": "Ecosphere signed webhook test", "requested_by": user}
        )
        key = "webhook_deliveries" if result["ok"] else "webhook_failures"
        telemetry.count(key, tenant_id=tenant, user_id=user)
        return result

    # -- OpenTelemetry GenAI trace export -----------------------------------

    @app.get("/v1/observability/genai")
    def observability_genai(
        limit: int = Query(default=10, ge=1, le=100),
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Return recent local run traces as an OTLP/HTTP JSON payload."""
        return traces.view(
            tenant_id=tenant,
            user_id=user,
            limit=limit,
            endpoint=settings.otel_endpoint,
            service_name=settings.otel_service_name,
            version=VERSION,
        )

    @app.post("/v1/observability/export")
    def observability_export(
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> dict:
        """Send OTLP JSON to the configured endpoint, or report local-only mode."""
        view = traces.view(
            tenant_id=tenant,
            user_id=user,
            limit=100,
            endpoint=settings.otel_endpoint,
            service_name=settings.otel_service_name,
            version=VERSION,
        )
        spans = view["span_count"]
        if spans == 0:
            return {
                "exported": False,
                "spans": 0,
                "reason": "No agent traces recorded for this user yet.",
                "caveat": OTEL_CAVEAT,
            }
        if not settings.otel_endpoint:
            return {
                "exported": False,
                "spans": spans,
                "reason": "ECOSPHERE_OTEL_ENDPOINT is not set. Local OTLP JSON only.",
                "otlp": view["otlp"],
                "caveat": OTEL_CAVEAT,
            }
        try:
            outcome = export_otlp(view["otlp"], settings.otel_endpoint)
        except Exception as exc:
            telemetry.count("otel_export_failures", tenant_id=tenant, user_id=user)
            return {
                "exported": False,
                "spans": spans,
                "reason": f"{type(exc).__name__}: {exc}",
                "caveat": OTEL_CAVEAT,
            }
        telemetry.count("otel_exports", tenant_id=tenant, user_id=user)
        return {"exported": True, "spans": spans, "outcome": outcome, "caveat": OTEL_CAVEAT}

    @app.post("/v1/evals/run", response_model=EvalRunResponse)
    def evals_run() -> EvalRunResponse:
        golden = EVALS_DIR / "golden-set.jsonl"
        thresholds = EVALS_DIR / "thresholds.json"
        if not golden.exists() or not thresholds.exists():
            raise HTTPException(
                status_code=503,
                detail=f"Eval files not found in {EVALS_DIR}. Set ECOSPHERE_EVALS_DIR.",
            )
        return EvalRunResponse(**run_golden_set(golden, thresholds))

    if CONSOLE_DIR.exists():
        app.mount("/console", StaticFiles(directory=CONSOLE_DIR), name="console")

        @app.get("/", include_in_schema=False)
        def console() -> FileResponse:
            return FileResponse(CONSOLE_DIR / "index.html")

    return app


app = create_app()
