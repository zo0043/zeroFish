from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import Principal

SCHEMA_TRANSLATE_MAP = {
    "event_core": None,
    "scenario": None,
    "audit": None,
    "evidence": None,
    "analysis": None,
    "advice": None,
    "read_models": None,
}


@pytest.fixture
async def streams_env() -> AsyncIterator[tuple[async_sessionmaker[AsyncSession], UUID, UUID]]:
    from app.infrastructure.db.base import Base
    from app.infrastructure.db import models as _models  # noqa: F401
    from app.infrastructure.db.models import Event, Operation

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    engine = engine.execution_options(schema_translate_map=SCHEMA_TRANSLATE_MAP)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    workspace_id = UUID("00000000-0000-0000-0000-00000000a001")

    from app.domain.enums import EventKind, EventStatus, OperationStatus, Severity, UncertaintyLevel

    async with session_factory() as session:
        seeded_event = Event(
            workspace_id=workspace_id,
            title="Stream auth event",
            slug="stream-auth-event",
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.MEDIUM,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by="stream-user",
        )
        session.add(seeded_event)
        await session.flush()

        seeded_operation = Operation(
            workspace_id=workspace_id,
            kind="event_create",
            target_type="event",
            target_id=str(seeded_event.id),
            status=OperationStatus.ACCEPTED,
            stage="queued",
            progress=0,
            requested_by="stream-user",
        )
        session.add(seeded_operation)
        await session.commit()
        event_id = seeded_event.id
        operation_id = seeded_operation.id

    yield session_factory, event_id, operation_id
    await engine.dispose()


@pytest.mark.asyncio
async def test_stream_event_updates_enforces_workspace_access(streams_env) -> None:
    from fastapi import HTTPException

    from app.api.routes.streams import stream_event_updates

    session_factory, event_id, _ = streams_env
    principal = Principal(
        user_id="outsider",
        workspace_id=UUID("00000000-0000-0000-0000-00000000a099"),
        roles=["admin"],
    )

    async with session_factory() as session:
        with pytest.raises(HTTPException) as excinfo:
            await stream_event_updates(event_id, session, principal, None)

    assert excinfo.value.status_code == 403


@pytest.mark.asyncio
async def test_stream_operation_updates_enforces_workspace_access(streams_env) -> None:
    from fastapi import HTTPException

    from app.api.routes.streams import stream_operation_updates

    session_factory, _, operation_id = streams_env
    principal = Principal(
        user_id="outsider",
        workspace_id=UUID("00000000-0000-0000-0000-00000000a099"),
        roles=["admin"],
    )

    async with session_factory() as session:
        with pytest.raises(HTTPException) as excinfo:
            await stream_operation_updates(operation_id, session, principal, None)

    assert excinfo.value.status_code == 403


@pytest.mark.asyncio
async def test_sse_stream_skips_last_event_id_and_duplicate_messages() -> None:
    from app.api.routes.streams import _sse_stream
    from app.infrastructure.streaming.sse_bus import SseMessage

    queue: asyncio.Queue[SseMessage] = asyncio.Queue()
    await queue.put(SseMessage(event="operation.progress", id="evt-1", data={"progress": 10}))
    await queue.put(SseMessage(event="operation.progress", id="evt-1", data={"progress": 20}))
    await queue.put(SseMessage(event="operation.progress", id="evt-2", data={"progress": 30}))

    iterator = _sse_stream(queue=queue, last_event_id="evt-1")
    chunk = await asyncio.wait_for(anext(iterator), timeout=1)
    await iterator.aclose()

    assert "id: evt-2" in chunk
    assert '"progress": 30' in chunk


@pytest.mark.asyncio
async def test_sse_stream_emits_heartbeat_comments_when_idle(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.routes import streams as streams_route
    from app.infrastructure.streaming.sse_bus import SseMessage

    monkeypatch.setattr(streams_route, "_HEARTBEAT_SECONDS", 0.01)
    queue: asyncio.Queue[SseMessage] = asyncio.Queue()

    iterator = streams_route._sse_stream(queue=queue, last_event_id=None)
    chunk = await asyncio.wait_for(anext(iterator), timeout=1)
    await iterator.aclose()

    assert chunk == ": heartbeat\n\n"


def test_streaming_headers_disable_proxy_buffering_and_cache() -> None:
    from app.api.routes.streams import _streaming_headers

    headers = _streaming_headers()

    assert headers == {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
