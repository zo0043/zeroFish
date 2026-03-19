from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any
from uuid import UUID


@dataclass(frozen=True, slots=True)
class SseMessage:
    event: str
    id: str | None
    data: dict[str, Any]


class InMemorySseBus:
    def __init__(self) -> None:
        self._event_channels: dict[str, set[asyncio.Queue[SseMessage]]] = defaultdict(set)
        self._operation_channels: dict[str, set[asyncio.Queue[SseMessage]]] = defaultdict(set)

    @asynccontextmanager
    async def subscribe_event(self, event_id: UUID | str) -> AsyncIterator[asyncio.Queue[SseMessage]]:
        queue: asyncio.Queue[SseMessage] = asyncio.Queue()
        channel = str(event_id)
        self._event_channels[channel].add(queue)
        try:
            yield queue
        finally:
            self._event_channels[channel].discard(queue)
            if not self._event_channels[channel]:
                self._event_channels.pop(channel, None)

    @asynccontextmanager
    async def subscribe_operation(self, operation_id: UUID | str) -> AsyncIterator[asyncio.Queue[SseMessage]]:
        queue: asyncio.Queue[SseMessage] = asyncio.Queue()
        channel = str(operation_id)
        self._operation_channels[channel].add(queue)
        try:
            yield queue
        finally:
            self._operation_channels[channel].discard(queue)
            if not self._operation_channels[channel]:
                self._operation_channels.pop(channel, None)

    async def publish_event(self, event_id: UUID | str, message: SseMessage) -> None:
        for queue in tuple(self._event_channels.get(str(event_id), ())):
            await queue.put(message)

    async def publish_operation(self, operation_id: UUID | str, message: SseMessage) -> None:
        for queue in tuple(self._operation_channels.get(str(operation_id), ())):
            await queue.put(message)

    def reset(self) -> None:
        self._event_channels.clear()
        self._operation_channels.clear()


def format_sse_message(message: SseMessage) -> str:
    parts = [f"event: {message.event}"]
    if message.id is not None:
        parts.append(f"id: {message.id}")
    parts.append(f"data: {json.dumps(message.data, ensure_ascii=True)}")
    return "\n".join(parts) + "\n\n"


_SSE_BUS = InMemorySseBus()


def get_sse_bus() -> InMemorySseBus:
    return _SSE_BUS
