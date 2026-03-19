from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.api.dependencies import PrincipalDep
from app.infrastructure.streaming import format_sse_message, get_sse_bus

router = APIRouter(prefix="/api/v1/stream", tags=["Streams"])


async def _event_stream(event_id: UUID) -> AsyncIterator[str]:
    async with get_sse_bus().subscribe_event(event_id) as queue:
        while True:
            message = await queue.get()
            yield format_sse_message(message)


async def _operation_stream(operation_id: UUID) -> AsyncIterator[str]:
    async with get_sse_bus().subscribe_operation(operation_id) as queue:
        while True:
            message = await queue.get()
            yield format_sse_message(message)


@router.get("/events/{event_id}", operation_id="streamEventUpdates")
async def stream_event_updates(event_id: UUID, _: PrincipalDep) -> StreamingResponse:
    return StreamingResponse(_event_stream(event_id), media_type="text/event-stream")


@router.get("/operations/{operation_id}", operation_id="streamOperationUpdates")
async def stream_operation_updates(operation_id: UUID, _: PrincipalDep) -> StreamingResponse:
    return StreamingResponse(_operation_stream(operation_id), media_type="text/event-stream")
