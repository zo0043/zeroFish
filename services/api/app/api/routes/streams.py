from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, Header
from fastapi.responses import StreamingResponse

from app.api.dependencies import PrincipalDep
from app.infrastructure.streaming import format_sse_message, get_sse_bus

router = APIRouter(prefix="/api/v1/stream", tags=["Streams"])
HEARTBEAT_INTERVAL_SECONDS = 15.0


async def _stream_queue(
    queue,
    *,
    last_event_id: str | None = None,
    heartbeat_interval: float = HEARTBEAT_INTERVAL_SECONDS,
) -> AsyncIterator[str]:
    while True:
        try:
            message = await asyncio.wait_for(queue.get(), timeout=heartbeat_interval)
        except asyncio.TimeoutError:
            yield ": heartbeat\n\n"
            continue

        if last_event_id is not None and message.id == last_event_id:
            continue

        yield format_sse_message(message)


async def _event_stream(
    event_id: UUID,
    *,
    last_event_id: str | None = None,
    heartbeat_interval: float = HEARTBEAT_INTERVAL_SECONDS,
) -> AsyncIterator[str]:
    async with get_sse_bus().subscribe_event(event_id) as queue:
        async for chunk in _stream_queue(
            queue,
            last_event_id=last_event_id,
            heartbeat_interval=heartbeat_interval,
        ):
            yield chunk


async def _operation_stream(
    operation_id: UUID,
    *,
    last_event_id: str | None = None,
    heartbeat_interval: float = HEARTBEAT_INTERVAL_SECONDS,
) -> AsyncIterator[str]:
    async with get_sse_bus().subscribe_operation(operation_id) as queue:
        async for chunk in _stream_queue(
            queue,
            last_event_id=last_event_id,
            heartbeat_interval=heartbeat_interval,
        ):
            yield chunk


@router.get("/events/{event_id}", operation_id="streamEventUpdates")
async def stream_event_updates(
    event_id: UUID,
    _: PrincipalDep,
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
) -> StreamingResponse:
    return StreamingResponse(_event_stream(event_id, last_event_id=last_event_id), media_type="text/event-stream")


@router.get("/operations/{operation_id}", operation_id="streamOperationUpdates")
async def stream_operation_updates(
    operation_id: UUID,
    _: PrincipalDep,
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
) -> StreamingResponse:
    return StreamingResponse(
        _operation_stream(operation_id, last_event_id=last_event_id),
        media_type="text/event-stream",
    )
