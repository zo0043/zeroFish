from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select

from app.domain.enums import OutboxEventType
from app.infrastructure.db.models import OutboxEvent
from app.infrastructure.db.outbox_contracts import OutboxPayload, dump_outbox_payload
from app.infrastructure.db.repositories.base import Repository


class OutboxRepository(Repository[OutboxEvent]):
    model = OutboxEvent

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    async def enqueue(
        self,
        *,
        workspace_id: UUID,
        event_type: OutboxEventType,
        aggregate_type: str,
        aggregate_id: str,
        payload: OutboxPayload | dict[str, Any],
    ) -> OutboxEvent:
        message = OutboxEvent(
            workspace_id=workspace_id,
            event_type=event_type,
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            payload=dump_outbox_payload(payload),
        )
        return await self.add(message)

    async def list_pending(self, *, limit: int = 100) -> list[OutboxEvent]:
        stmt = (
            select(OutboxEvent)
            .where(OutboxEvent.published_at.is_(None))
            .order_by(OutboxEvent.created_at.asc())
            .limit(limit)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def mark_published(self, message: OutboxEvent) -> OutboxEvent:
        message.published_at = self._now()
        message.failed_at = None
        await self.flush()
        return message

    async def mark_failed(self, message: OutboxEvent) -> OutboxEvent:
        message.retry_count += 1
        message.failed_at = self._now()
        await self.flush()
        return message
