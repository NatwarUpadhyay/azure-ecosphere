"""HTTP API for Ecosphere memory.

Endpoints:
- GET  /healthz
- POST /v1/memory/turn        one chat message through the harness (extract, remember, recall, answer)
- POST /v1/memory/remember
- POST /v1/memory/recall
- POST /v1/memory/forget
- GET  /v1/memory/items
- GET  /v1/memory/audit
- POST /v1/memory/consolidate
- POST /v1/evals/run

Identity: tenant and user ids come from the X-Ecosphere-Tenant and
X-Ecosphere-User headers. In Azure the API gateway injects them from a
validated token, so the API never trusts body fields for identity. Local
mode gets them from the console or curl.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .answer import build_model_client
from .config import Settings
from .evals import run_golden_set
from .harness import run_turn
from .models import (
    ConsolidateResponse,
    EvalRunResponse,
    ForgetRequest,
    ForgetResponse,
    MemoryItem,
    RecallRequest,
    RecallResponse,
    RememberRequest,
    TurnRequest,
    TurnResponse,
)
from .service import InvalidMemoryRequest, MemoryService, SensitiveContentError
from .store import InMemoryStore
from .store_cosmos import CosmosMemoryStore

VERSION = "0.3.0"
CONSOLE_DIR = Path(__file__).parent / "console"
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
    memory = service or MemoryService(build_store(settings))

    app = FastAPI(
        title="Ecosphere Memory API",
        version=VERSION,
        description="Governed memory for Azure AI agents.",
    )
    app.state.service = memory
    app.state.settings = settings
    model = build_model_client(settings)
    app.state.model = model
    answer_mode = "model" if model is not None else "deterministic"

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
        try:
            result = run_turn(
                memory,
                tenant_id=tenant,
                user_id=user,
                message=request.message,
                session_id=request.session_id,
                model=model,
            )
        except InvalidMemoryRequest as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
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

    @app.post("/v1/memory/consolidate", response_model=ConsolidateResponse)
    def consolidate(
        tenant: str = Depends(tenant_id),
        user: str = Depends(user_id),
    ) -> ConsolidateResponse:
        stats = memory.consolidate(tenant_id=tenant, user_id=user)
        return ConsolidateResponse(**stats)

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
