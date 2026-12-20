"""FastAPI application factory with CORS, timing telemetry, and RFC 9457 error handling."""

from __future__ import annotations

import os
import time
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from server.api.routes import router


def create_app() -> FastAPI:
    """Create and configure the Veraxus FastAPI server application."""
    app = FastAPI(
        title="Veraxus Analytics Server API",
        version="1.0.0",
        description="Decoupled Python backend API for Veraxus business analytics and zero-hallucination SQL engine.",
    )

    origins_raw = os.environ.get("VERAXUS_CORS_ORIGINS", "http://localhost:3000,http://localhost:8501")
    allow_origins = [o.strip() for o in origins_raw.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def _timing_middleware(request: Request, call_next):
        t0 = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
        return response

    @app.exception_handler(HTTPException)
    async def _rfc9457_http_exception_handler(request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            media_type="application/problem+json",
            content={
                "type": "about:blank",
                "title": "Request Error",
                "status": exc.status_code,
                "detail": str(exc.detail),
                "instance": str(request.url.path),
            },
        )

    app.include_router(router)
    return app


app = create_app()
