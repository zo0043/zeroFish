from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import Principal, get_current_principal
from app.infrastructure.db.session import get_db_session
from app.main import app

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
async def streaming_env() -> AsyncIterator[tuple[AsyncClient, async_sessionmaker[AsyncSession], Principal]]:
    from app.infrastructure.db.base import Base
    from app.infrastructure.db import models as _models  # noqa: F401
    from app.infrastructure.streaming.sse_bus import get_sse_bus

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
    principal = Principal(
        user_id="stream-operator",
        workspace_id=UUID("00000000-0000-0000-0000-000000000555"),
        roles=["admin"],
    )

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def override_principal() -> Principal:
        return principal

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_current_principal] = override_principal
    get_sse_bus().reset()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver", timeout=5.0) as client:
        yield client, session_factory, principal

    app.dependency_overrides.clear()
    get_sse_bus().reset()
    await engine.dispose()


@pytest.mark.asyncio
async def test_event_stream_emits_bus_published_messages(streaming_env) -> None:
    _, _, principal = streaming_env

    from app.api.routes.streams import stream_event_updates
    from app.infrastructure.streaming.sse_bus import SseMessage, get_sse_bus

    event_id = uuid4()
    bus = get_sse_bus()
    response = await stream_event_updates(event_id, principal)

    assert response.media_type == "text/event-stream"

    reader_task = asyncio.create_task(anext(response.body_iterator))
    await asyncio.sleep(0.05)
    await bus.publish_event(
        event_id,
        SseMessage(
            event="event.version.created",
            id="evt-msg-1",
            data={"event_id": str(event_id), "version_no": 2},
        ),
    )
    chunk = await asyncio.wait_for(reader_task, timeout=1)
    if isinstance(chunk, bytes):
        chunk = chunk.decode()

    assert "event: event.version.created" in chunk
    assert "id: evt-msg-1" in chunk
    assert '"event_id": "' + str(event_id) + '"' in chunk
    assert '"version_no": 2' in chunk

    await response.body_iterator.aclose()


@pytest.mark.asyncio
async def test_event_stream_skips_last_event_id_on_reconnect(streaming_env) -> None:
    _, _, principal = streaming_env

    from app.api.routes.streams import stream_event_updates
    from app.infrastructure.streaming.sse_bus import SseMessage, get_sse_bus

    event_id = uuid4()
    bus = get_sse_bus()
    response = await stream_event_updates(event_id, principal, last_event_id="evt-msg-1")

    reader_task = asyncio.create_task(anext(response.body_iterator))
    await asyncio.sleep(0.05)
    await bus.publish_event(
        event_id,
        SseMessage(
            event="event.version.created",
            id="evt-msg-1",
            data={"event_id": str(event_id), "version_no": 2},
        ),
    )
    await bus.publish_event(
        event_id,
        SseMessage(
            event="event.version.created",
            id="evt-msg-2",
            data={"event_id": str(event_id), "version_no": 3},
        ),
    )
    chunk = await asyncio.wait_for(reader_task, timeout=1)
    if isinstance(chunk, bytes):
        chunk = chunk.decode()

    assert "id: evt-msg-1" not in chunk
    assert "id: evt-msg-2" in chunk
    assert '"version_no": 3' in chunk

    await response.body_iterator.aclose()


@pytest.mark.asyncio
async def test_event_stream_emits_heartbeat_when_idle(streaming_env) -> None:
    _, _, principal = streaming_env

    from app.api.routes.streams import _event_stream

    event_id = uuid4()
    body_iterator = _event_stream(event_id, heartbeat_interval=0.01)
    chunk = await asyncio.wait_for(anext(body_iterator), timeout=1)
    if isinstance(chunk, bytes):
        chunk = chunk.decode()

    assert chunk == ": heartbeat\n\n"

    await body_iterator.aclose()


@pytest.mark.asyncio
async def test_consume_pending_outbox_publishes_to_event_and_operation_channels(streaming_env) -> None:
    _, session_factory, principal = streaming_env

    from app.domain.enums import OutboxEventType
    from app.infrastructure.db.models import OutboxEvent
    from app.infrastructure.db.outbox_contracts import EventVersionCreatedPayload, OperationCompletedPayload
    from app.infrastructure.db.repositories.outbox import OutboxRepository
    from app.infrastructure.outbox.consumer import consume_pending_outbox
    from app.infrastructure.streaming.sse_bus import get_sse_bus

    event_id = uuid4()
    version_id = uuid4()
    operation_id = uuid4()
    bus = get_sse_bus()

    async with session_factory() as session:
        repository = OutboxRepository(session)
        event_message = await repository.enqueue(
            workspace_id=principal.workspace_id,
            event_type=OutboxEventType.EVENT_VERSION_CREATED,
            aggregate_type="event",
            aggregate_id=str(event_id),
            payload=EventVersionCreatedPayload(
                event_id=event_id,
                event_version_id=version_id,
                version_no=3,
                triggered_by=principal.user_id,
            ),
        )
        operation_message = await repository.enqueue(
            workspace_id=principal.workspace_id,
            event_type=OutboxEventType.OPERATION_COMPLETED,
            aggregate_type="operation",
            aggregate_id=str(operation_id),
            payload=OperationCompletedPayload(
                operation_id=operation_id,
                status="succeeded",
                triggered_by=principal.user_id,
            ),
        )
        await session.commit()

    async with bus.subscribe_event(event_id) as event_queue, bus.subscribe_operation(operation_id) as operation_queue:
        processed = await consume_pending_outbox(session_factory, bus=bus, limit=10)
        event_payload = await asyncio.wait_for(event_queue.get(), timeout=1)
        operation_payload = await asyncio.wait_for(operation_queue.get(), timeout=1)

    assert processed == 2
    assert event_payload.event == "event.version.created"
    assert event_payload.id == str(event_message.id)
    assert event_payload.data["event_id"] == str(event_id)
    assert operation_payload.event == "operation.completed"
    assert operation_payload.id == str(operation_message.id)
    assert operation_payload.data["operation_id"] == str(operation_id)

    async with session_factory() as session:
        rows = list((await session.execute(select(OutboxEvent).order_by(OutboxEvent.created_at.asc()))).scalars())
        assert len(rows) == 2
        assert rows[0].published_at is not None
        assert rows[1].published_at is not None
        assert rows[0].failed_at is None
        assert rows[1].failed_at is None


@pytest.mark.asyncio
async def test_consume_pending_outbox_publishes_operation_progress_to_event_and_operation_channels(streaming_env) -> None:
    _, session_factory, principal = streaming_env

    from app.domain.enums import OutboxEventType
    from app.infrastructure.db.outbox_contracts import OperationProgressPayload
    from app.infrastructure.db.repositories.outbox import OutboxRepository
    from app.infrastructure.outbox.consumer import consume_pending_outbox
    from app.infrastructure.streaming.sse_bus import get_sse_bus

    event_id = uuid4()
    operation_id = uuid4()
    bus = get_sse_bus()

    async with session_factory() as session:
        message = await OutboxRepository(session).enqueue(
            workspace_id=principal.workspace_id,
            event_type=OutboxEventType.OPERATION_PROGRESS,
            aggregate_type="operation",
            aggregate_id=str(operation_id),
            payload=OperationProgressPayload(
                operation_id=operation_id,
                event_id=event_id,
                status="running",
                stage="replay_started",
                progress=40,
                triggered_by=principal.user_id,
            ),
        )
        await session.commit()

    async with bus.subscribe_event(event_id) as event_queue, bus.subscribe_operation(operation_id) as operation_queue:
        processed = await consume_pending_outbox(session_factory, bus=bus, limit=10)
        event_payload = await asyncio.wait_for(event_queue.get(), timeout=1)
        operation_payload = await asyncio.wait_for(operation_queue.get(), timeout=1)

    assert processed == 1
    assert event_payload.event == "operation.progress"
    assert event_payload.id == str(message.id)
    assert event_payload.data["event_id"] == str(event_id)
    assert event_payload.data["operation_id"] == str(operation_id)
    assert operation_payload.event == "operation.progress"
    assert operation_payload.id == str(message.id)
    assert operation_payload.data["event_id"] == str(event_id)
    assert operation_payload.data["operation_id"] == str(operation_id)
