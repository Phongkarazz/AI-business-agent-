"""FastAPI route definitions for Veraxus backend API (v1)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from server.api.schemas import (
    DashboardOverviewResponse,
    HealthResponse,
    QueryRequest,
    QueryResponse,
    SchemaResponse,
)
from server.api.services import (
    execute_query_turn,
    get_dashboard_overview,
    inspect_schema_summary,
    stream_query_turn,
)

router = APIRouter()


@router.get("/healthz", response_model=HealthResponse, tags=["system"])
def healthz() -> HealthResponse:
    return HealthResponse()


@router.get("/api/v1/schema", response_model=SchemaResponse, tags=["analytics"])
def api_get_schema(source: str = Query(default="demo_chocolate")) -> SchemaResponse:
    try:
        return SchemaResponse(**inspect_schema_summary(source=source))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/api/v1/dashboard/overview", response_model=DashboardOverviewResponse, tags=["analytics"])
def api_dashboard_overview(source: str = Query(default="demo_chocolate")) -> DashboardOverviewResponse:
    try:
        return DashboardOverviewResponse(**get_dashboard_overview(source=source))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/v1/query", response_model=QueryResponse, tags=["analytics"])
def api_run_query(payload: QueryRequest) -> QueryResponse:
    try:
        result = execute_query_turn(
            question=payload.question,
            source=payload.source,
            lang=payload.lang,
            provider=payload.provider,
            model_name=payload.model_name,
            enable_auto_insights=payload.enable_auto_insights,
            history=[h.model_dump() for h in payload.history],
        )
        return QueryResponse(**result)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/v1/query/stream", tags=["analytics"])
def api_stream_query(payload: QueryRequest) -> StreamingResponse:
    """Stream structured AI Agent events via Server-Sent Events (SSE).

    Uses a synchronous handler so Starlette runs the blocking generator in its threadpool.
    """
    try:
        gen = stream_query_turn(
            question=payload.question,
            source=payload.source,
            lang=payload.lang,
            provider=payload.provider,
            model_name=payload.model_name,
            enable_auto_insights=payload.enable_auto_insights,
            history=[h.model_dump() for h in payload.history],
        )
        return StreamingResponse(
            gen,
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
