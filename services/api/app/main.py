from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request

from app.api.router import api_router
from app.core.config import get_settings
from app.infrastructure.db.session import SessionLocal, dispose_engine
from app.infrastructure.observability import bind_trace_context
from app.infrastructure.outbox.relay import OutboxRelay
from app.openapi import load_contract_openapi


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    relay: OutboxRelay | None = None
    if settings.outbox_relay_enabled:
        relay = OutboxRelay(
            SessionLocal,
            poll_interval_seconds=settings.outbox_relay_poll_interval_seconds,
            batch_limit=settings.outbox_relay_batch_limit,
        )
        await relay.start()
        app.state.outbox_relay = relay
    try:
        yield
    finally:
        if relay is not None:
            await relay.stop()
        await dispose_engine()


app = FastAPI(
    title="Financial Policy & Geopolitical Event-Driven Multi-Group Behavior Prediction Engine API",
    version="1.0.0",
    summary="FastAPI route skeleton generated from the initial OpenAPI contract.",
    lifespan=lifespan,
)


@app.middleware("http")
async def trace_request(request: Request, call_next):
    lowered_headers = {key.lower(): value for key, value in request.headers.items()}
    trace_headers = {
        "X-Request-ID": lowered_headers["x-request-id"]
        if "x-request-id" in lowered_headers
        else None,
        "X-Correlation-ID": lowered_headers["x-correlation-id"]
        if "x-correlation-id" in lowered_headers
        else None,
        "X-Trace-ID": lowered_headers["x-trace-id"] if "x-trace-id" in lowered_headers else None,
    }
    with bind_trace_context({key: value for key, value in trace_headers.items() if value is not None}) as trace_context:
        response = await call_next(request)
    for header_name, header_value in trace_context.as_headers().items():
        response.headers[header_name] = header_value
    return response


app.include_router(api_router)


def custom_openapi() -> dict[str, Any]:
    return load_contract_openapi(app)


app.openapi = custom_openapi


@app.get("/healthz", include_in_schema=False)
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
