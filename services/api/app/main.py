from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import get_settings
from app.infrastructure.db.session import SessionLocal, dispose_engine
from app.infrastructure.observability import (
    CORRELATION_ID_HEADER,
    reset_correlation_id,
    resolve_request_correlation_id,
    set_correlation_id,
)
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
app.include_router(api_router)


@app.middleware("http")
async def correlation_middleware(request, call_next):
    correlation_id = resolve_request_correlation_id(request)
    token = set_correlation_id(correlation_id)
    request.state.correlation_id = correlation_id
    try:
        response = await call_next(request)
    finally:
        reset_correlation_id(token)
    response.headers[CORRELATION_ID_HEADER] = correlation_id
    return response


def custom_openapi() -> dict[str, Any]:
    return load_contract_openapi(app)


app.openapi = custom_openapi


@app.get("/healthz", include_in_schema=False)
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
