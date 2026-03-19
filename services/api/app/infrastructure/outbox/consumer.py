from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.infrastructure.db.repositories.outbox import OutboxRepository
from app.infrastructure.outbox.dispatcher import OutboxDispatcher
from app.infrastructure.streaming.sse_bus import InMemorySseBus, get_sse_bus


async def consume_pending_outbox(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    bus: InMemorySseBus | None = None,
    limit: int = 100,
) -> int:
    async with session_factory() as session:
        dispatcher = OutboxDispatcher(session, bus or get_sse_bus())
        repository = OutboxRepository(session)
        messages = await repository.list_pending(limit=limit)
        processed = 0

        for message in messages:
            try:
                await dispatcher.dispatch(message)
                await repository.mark_published(message)
                processed += 1
            except Exception:
                await repository.mark_failed(message)

        await session.commit()
        return processed
