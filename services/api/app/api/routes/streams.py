from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header
from fastapi.responses import StreamingResponse

from app.api.authorization import require_event_access, require_operation_access
from app.api.dependencies import DbSessionFactoryDep, PrincipalDep
from app.infrastructure.streaming import SseMessage, format_sse_message, get_sse_bus

router = APIRouter(prefix="/api/v1/stream", tags=["Streams"])
_HEARTBEAT_SECONDS = 15


async def _sse_stream(
    *,
    queue: asyncio.Queue[SseMessage],
    last_event_id: str | None,
) -> AsyncGenerator[str, None]:
    tracked_ids: list[str] = []
    delivered_ids: set[str] = set()
    if last_event_id:
        delivered_ids.add(last_event_id)
        tracked_ids.append(last_event_id)

    while True:
        try:
            message = await asyncio.wait_for(queue.get(), timeout=_HEARTBEAT_SECONDS)
        except TimeoutError:
            yield ": heartbeat\n\n"
            continue

        if message.id is not None:
            if message.id in delivered_ids:
                continue
            delivered_ids.add(message.id)
            tracked_ids.append(message.id)
            if len(tracked_ids) > 256:
                removed_id = tracked_ids.pop(0)
                delivered_ids.discard(removed_id)

        yield format_sse_message(message)


async def _event_stream(event_id: UUID, *, last_event_id: str | None) -> AsyncGenerator[str, None]:
    async with get_sse_bus().subscribe_event(event_id) as queue:
        async for chunk in _sse_stream(queue=queue, last_event_id=last_event_id):
            yield chunk


async def _operation_stream(operation_id: UUID, *, last_event_id: str | None) -> AsyncGenerator[str, None]:
    async with get_sse_bus().subscribe_operation(operation_id) as queue:
        async for chunk in _sse_stream(queue=queue, last_event_id=last_event_id):
            yield chunk


def _streaming_headers() -> dict[str, str]:
    return {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }


@router.get("/events/{event_id}", operation_id="streamEventUpdates")
async def stream_event_updates(
    event_id: UUID,
    session_factory: DbSessionFactoryDep,
    principal: PrincipalDep,
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
) -> StreamingResponse:
    async with session_factory() as session:
        await require_event_access(
            session,
            principal=principal,
            event_id=event_id,
            permission="view_event",
        )
    return StreamingResponse(
        _event_stream(event_id, last_event_id=last_event_id),
        media_type="text/event-stream",
        headers=_streaming_headers(),
    )


@router.get("/operations/{operation_id}", operation_id="streamOperationUpdates")
async def stream_operation_updates(
    operation_id: UUID,
    session_factory: DbSessionFactoryDep,
    principal: PrincipalDep,
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
) -> StreamingResponse:
    async with session_factory() as session:
        await require_operation_access(
            session,
            principal=principal,
            operation_id=operation_id,
            permission="view_event",
        )
    return StreamingResponse(
        _operation_stream(operation_id, last_event_id=last_event_id),
        media_type="text/event-stream",
        headers=_streaming_headers(),
    )
