"""FastAPI route definitions for Veraxus backend API (v1)."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from server.api.schemas import (
    DashboardOverviewResponse,
    HealthResponse,
    QueryRequest,
    QueryResponse,
    SchemaResponse,
    SessionCreateRequest,
    SessionDetailResponse,
    SessionSummary,
)
from server.api.services import (
    create_session_record,
    delete_session_record,
    execute_query_turn,
    get_dashboard_overview,
    get_session_record,
    inspect_schema_summary,
    list_session_records,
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
            session_id=payload.session_id,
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
            session_id=payload.session_id,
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


@router.post("/api/v1/sessions", response_model=SessionSummary, tags=["sessions"])
def api_create_session(payload: SessionCreateRequest) -> SessionSummary:
    return SessionSummary(**create_session_record(source=payload.source, title=payload.title))


@router.get("/api/v1/sessions", response_model=List[SessionSummary], tags=["sessions"])
def api_list_sessions(
    limit: int = Query(default=20, ge=1, le=100),
    source: Optional[str] = Query(default=None),
) -> List[SessionSummary]:
    return [SessionSummary(**item) for item in list_session_records(limit=limit, source=source)]


@router.get("/api/v1/sessions/{session_id}", response_model=SessionDetailResponse, tags=["sessions"])
def api_get_session(session_id: str) -> SessionDetailResponse:
    record = get_session_record(session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return SessionDetailResponse(**record)


@router.delete("/api/v1/sessions/{session_id}", tags=["sessions"])
def api_delete_session(session_id: str) -> dict:
    deleted = delete_session_record(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return {"deleted": True, "session_id": session_id}
