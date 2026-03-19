from __future__ import annotations

import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.infrastructure.outbox.consumer import consume_pending_outbox
from app.infrastructure.streaming.sse_bus import InMemorySseBus, get_sse_bus

logger = logging.getLogger(__name__)


class OutboxRelay:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        bus: InMemorySseBus | None = None,
        poll_interval_seconds: float = 1.0,
        batch_limit: int = 100,
    ) -> None:
        self._session_factory = session_factory
        self._bus = bus or get_sse_bus()
        self._poll_interval_seconds = poll_interval_seconds
        self._batch_limit = batch_limit
        self._stop_event = asyncio.Event()
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        self._stop_event = asyncio.Event()
        self._task = asyncio.create_task(self._run(), name="outbox-relay")

    async def stop(self) -> None:
        if self._task is None:
            return
        self._stop_event.set()
        await self._task
        self._task = None

    async def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                await consume_pending_outbox(
                    self._session_factory,
                    bus=self._bus,
                    limit=self._batch_limit,
                )
            except Exception:
                logger.exception("Outbox relay tick failed")

            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=self._poll_interval_seconds)
            except asyncio.TimeoutError:
                continue
