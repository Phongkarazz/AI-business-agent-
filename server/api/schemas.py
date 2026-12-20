"""Pydantic v2 request/response DTOs for Veraxus HTTP API (server/api)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "veraxus-server"
    version: str = "1.0.0"


class TableSchemaItem(BaseModel):
    name: str
    columns: List[Dict[str, str]] = Field(default_factory=list)


class SchemaResponse(BaseModel):
    source: str
    tables: List[TableSchemaItem] = Field(default_factory=list)
    schema_text: str = ""
    elapsed_ms: float = 0.0


class ChatTurnItem(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    sql: Optional[str] = None
    columns: List[str] = Field(default_factory=list)
    row_count: int = 0
    summary: str = ""


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    source: str = Field(default="demo_chocolate", description="demo_chocolate | demo_yen_sao | workspace:<name>")
    lang: str = Field(default="vi", pattern="^(vi|en)$")
    provider: str = Field(default="")
    model_name: str = Field(default="")
    enable_auto_insights: bool = True
    history: List[ChatTurnItem] = Field(default_factory=list, max_length=10)
    session_id: Optional[str] = Field(default=None, max_length=64)


class SessionCreateRequest(BaseModel):
    source: str = Field(default="demo_chocolate")
    title: str = Field(default="", max_length=120)


class SessionSummary(BaseModel):
    session_id: str
    source: str
    title: str = ""
    query_state: Dict[str, Any] = Field(default_factory=dict)
    turn_count: int = 0
    created_at: str
    updated_at: str


class SessionDetailResponse(SessionSummary):
    turns: List[Dict[str, Any]] = Field(default_factory=list)


class QueryResponse(BaseModel):
    query: str
    sql: Optional[str] = None
    explanation: str = ""
    insights: Optional[str] = None
    columns: List[str] = Field(default_factory=list)
    rows: List[Dict[str, Any]] = Field(default_factory=list)
    row_count: int = 0
    followups: List[str] = Field(default_factory=list)
    error: Optional[str] = None
    timings: Dict[str, Any] = Field(default_factory=dict)


class DashboardOverviewResponse(BaseModel):
    source: str
    domain: str
    total_tables: int = 0
    total_records: int = 0
    tables: List[str] = Field(default_factory=list)
    summary: Dict[str, Any] = Field(default_factory=dict)
    elapsed_ms: float = 0.0
