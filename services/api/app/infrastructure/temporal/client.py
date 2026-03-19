from __future__ import annotations

import asyncio

from temporalio.client import Client

from app.core.config import get_settings

_temporal_client: Client | None = None
_temporal_client_lock: asyncio.Lock | None = None


def _get_client_lock() -> asyncio.Lock:
    global _temporal_client_lock
    if _temporal_client_lock is None:
        _temporal_client_lock = asyncio.Lock()
    return _temporal_client_lock


async def get_temporal_client() -> Client:
    global _temporal_client
    if _temporal_client is not None:
        return _temporal_client

    async with _get_client_lock():
        if _temporal_client is None:
            settings = get_settings()
            _temporal_client = await Client.connect(
                settings.temporal_host,
                namespace=settings.temporal_namespace,
            )
    return _temporal_client


def reset_temporal_client() -> None:
    global _temporal_client
    _temporal_client = None
