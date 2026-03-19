from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import OutboxEventType
from app.infrastructure.db.models import OutboxEvent
from app.infrastructure.streaming.sse_bus import InMemorySseBus, SseMessage, get_sse_bus
from app.read_models import refresh_dashboard_projection, refresh_workbench_projection


def _as_event_name(value: Any) -> str:
    if hasattr(value, "value"):
        return str(value.value)
    return str(value)


def _resolve_event_id(message: OutboxEvent) -> str | None:
    if message.aggregate_type == "event":
        return message.aggregate_id
    payload_event_id = (message.payload or {}).get("event_id")
    return str(payload_event_id) if payload_event_id is not None else None


def _resolve_operation_id(message: OutboxEvent) -> str | None:
    if message.aggregate_type == "operation":
        return message.aggregate_id
    payload_operation_id = (message.payload or {}).get("operation_id")
    return str(payload_operation_id) if payload_operation_id is not None else None


class OutboxDispatcher:
    def __init__(self, session: AsyncSession, bus: InMemorySseBus | None = None) -> None:
        self._session = session
        self._bus = bus or get_sse_bus()

    async def dispatch(self, message: OutboxEvent) -> None:
        event_id = _resolve_event_id(message)
        event_version_id = (message.payload or {}).get("event_version_id")
        if event_id is not None and message.event_type in {
            OutboxEventType.EVENT_CREATED,
            OutboxEventType.EVENT_VERSION_CREATED,
            OutboxEventType.EVENT_STATE_CHANGED,
            OutboxEventType.BRANCH_UPDATED,
            OutboxEventType.ADVICE_REVIEW_CHANGED,
        }:
            await refresh_dashboard_projection(self._session, event_id)
        if event_id is not None and message.event_type in {
            OutboxEventType.EVENT_VERSION_CREATED,
            OutboxEventType.BRANCH_UPDATED,
            OutboxEventType.ADVICE_REVIEW_CHANGED,
        }:
            await refresh_workbench_projection(self._session, event_id, event_version_id)

        event_name = _as_event_name(message.event_type)
        payload = dict(message.payload or {})
        sse_message = SseMessage(
            event=event_name,
            id=str(message.id),
            data={
                "outbox_event_id": str(message.id),
                "event_type": event_name,
                "aggregate_type": message.aggregate_type,
                "aggregate_id": message.aggregate_id,
                **payload,
            },
        )

        if event_id is not None:
            await self._bus.publish_event(event_id, sse_message)

        operation_id = _resolve_operation_id(message)
        if operation_id is not None:
            await self._bus.publish_operation(operation_id, sse_message)
