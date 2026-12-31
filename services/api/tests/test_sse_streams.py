from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import AsyncAdaptedQueuePool

from app.api.dependencies import Principal, get_current_principal, get_db_session_factory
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

    async def override_db_session_factory() -> async_sessionmaker[AsyncSession]:
        return session_factory

    async def override_principal() -> Principal:
        return principal

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_db_session_factory] = override_db_session_factory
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
    _, _, _ = streaming_env

    from app.api.routes.streams import _event_stream
    from app.infrastructure.streaming.sse_bus import SseMessage, get_sse_bus

    event_id = uuid4()
    bus = get_sse_bus()
    body_iterator = _event_stream(event_id, last_event_id=None)
    reader_task = asyncio.ensure_future(anext(body_iterator))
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


async def _open_asgi_stream(
    path: str,
) -> tuple[int, dict[str, str], asyncio.Queue[bytes], asyncio.Event, asyncio.Task[None]]:
    headers_received = asyncio.Event()
    disconnect_event = asyncio.Event()
    chunks: asyncio.Queue[bytes] = asyncio.Queue()
    status_holder: list[int] = []
    headers_holder: dict[str, str] = {}

    async def receive() -> dict[str, str]:
        await disconnect_event.wait()
        return {"type": "http.disconnect"}

    async def send(message: dict[str, object]) -> None:
        if message["type"] == "http.response.start":
            status_holder.append(int(message["status"]))
            raw_headers = message.get("headers", [])
            assert isinstance(raw_headers, list)
            for key, value in raw_headers:
                headers_holder[key.decode("latin-1").lower()] = value.decode("latin-1")
            headers_received.set()
        elif message["type"] == "http.response.body":
            body = message.get("body", b"")
            assert isinstance(body, bytes)
            if body:
                await chunks.put(body)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }
    task = asyncio.create_task(app(scope, receive, send))
    await asyncio.wait_for(headers_received.wait(), timeout=5.0)
    return status_holder[0], headers_holder, chunks, disconnect_event, task


async def _seed_event_and_operation(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    workspace_id: UUID,
    actor: str,
) -> tuple[UUID, UUID]:
    from app.domain.enums import EventKind, EventStatus, OperationStatus, Severity, UncertaintyLevel
    from app.infrastructure.db.models import Event, Operation

    async with session_factory() as session:
        seeded_event = Event(
            workspace_id=workspace_id,
            title="SSE regression event",
            slug=f"sse-regression-{uuid4().hex[:8]}",
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.MEDIUM,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by=actor,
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
            requested_by=actor,
        )
        session.add(seeded_operation)
        await session.commit()
        return seeded_event.id, seeded_operation.id


@pytest.mark.asyncio
async def test_sse_streams_release_db_sessions_before_streaming_starts(streaming_env) -> None:
    _, session_factory, principal = streaming_env
    from app.infrastructure.streaming.sse_bus import SseMessage, get_sse_bus

    event_id, operation_id = await _seed_event_and_operation(
        session_factory,
        workspace_id=principal.workspace_id,
        actor=principal.user_id,
    )

    active_sessions = 0
    total_sessions_opened = 0

    @asynccontextmanager
    async def tracked_session_cm() -> AsyncIterator[AsyncSession]:
        nonlocal active_sessions, total_sessions_opened
        async with session_factory() as session:
            active_sessions += 1
            total_sessions_opened += 1
            try:
                yield session
            finally:
                active_sessions -= 1

    async def tracked_db_session() -> AsyncIterator[AsyncSession]:
        async with tracked_session_cm() as session:
            yield session

    async def tracked_db_session_factory():
        return tracked_session_cm

    app.dependency_overrides[get_db_session] = tracked_db_session
    app.dependency_overrides[get_db_session_factory] = tracked_db_session_factory

    event_streams = await asyncio.gather(
        *(_open_asgi_stream(f"/api/v1/stream/events/{event_id}") for _ in range(10))
    )
    operation_streams = await asyncio.gather(
        *(_open_asgi_stream(f"/api/v1/stream/operations/{operation_id}") for _ in range(10))
    )

    try:
        for status_code, headers, _, _, _ in event_streams + operation_streams:
            assert status_code == 200
            assert headers["content-type"].startswith("text/event-stream")
            assert headers["cache-control"] == "no-cache"
            assert headers["x-accel-buffering"] == "no"

        assert total_sessions_opened == 20
        assert active_sessions == 0

        await get_sse_bus().publish_event(
            event_id,
            SseMessage(
                event="event.version.created",
                id="evt-live-1",
                data={"event_id": str(event_id), "version_no": 4},
            ),
        )
        chunk = await asyncio.wait_for(event_streams[0][2].get(), timeout=2.0)
        assert b"event: event.version.created" in chunk
        assert b"id: evt-live-1" in chunk
        assert active_sessions == 0
    finally:
        for _, _, _, disconnect_event, _ in event_streams + operation_streams:
            disconnect_event.set()
        await asyncio.wait_for(
            asyncio.gather(*(task for _, _, _, _, task in event_streams + operation_streams)),
            timeout=5.0,
        )

    assert active_sessions == 0


@pytest.mark.asyncio
async def test_sse_streams_do_not_exhaust_small_connection_pool(tmp_path: Path) -> None:
    from app.infrastructure.db import models as _models  # noqa: F401
    from app.infrastructure.db.base import Base
    from app.infrastructure.streaming.sse_bus import get_sse_bus

    db_path = tmp_path / "sse_pool_test.db"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_path}",
        poolclass=AsyncAdaptedQueuePool,
        pool_size=5,
        max_overflow=0,
        pool_timeout=1.0,
    )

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
        user_id="pool-operator",
        workspace_id=UUID("00000000-0000-0000-0000-000000000777"),
        roles=["admin"],
    )
    event_id, operation_id = await _seed_event_and_operation(
        session_factory,
        workspace_id=principal.workspace_id,
        actor=principal.user_id,
    )

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def override_db_session_factory() -> async_sessionmaker[AsyncSession]:
        return session_factory

    async def override_principal() -> Principal:
        return principal

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_db_session_factory] = override_db_session_factory
    app.dependency_overrides[get_current_principal] = override_principal
    get_sse_bus().reset()

    streams = []
    try:
        streams = await asyncio.gather(
            *(_open_asgi_stream(f"/api/v1/stream/events/{event_id}") for _ in range(5)),
            *(_open_asgi_stream(f"/api/v1/stream/operations/{operation_id}") for _ in range(5)),
        )
        assert all(status_code == 200 for status_code, _, _, _, _ in streams)
        assert engine.pool.checkedout() == 0

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver", timeout=2.0) as client:
            response = await client.get(f"/api/v1/events/{event_id}")

        assert response.status_code == 200
        assert response.json()["id"] == str(event_id)
        assert engine.pool.checkedout() == 0
    finally:
        for _, _, _, disconnect_event, _ in streams:
            disconnect_event.set()
        if streams:
            await asyncio.wait_for(
                asyncio.gather(*(task for _, _, _, _, task in streams)),
                timeout=5.0,
            )
        app.dependency_overrides.clear()
        get_sse_bus().reset()
        await engine.dispose()


@pytest.mark.asyncio
async def test_sse_streams_preserve_403_audit_and_404_responses(streaming_env) -> None:
    client, session_factory, principal = streaming_env
    from app.infrastructure.db.models import AuditLog

    event_id, operation_id = await _seed_event_and_operation(
        session_factory,
        workspace_id=principal.workspace_id,
        actor=principal.user_id,
    )

    # 404 missing resources
    missing_event = await client.get(f"/api/v1/stream/events/{uuid4()}")
    missing_operation = await client.get(f"/api/v1/stream/operations/{uuid4()}")
    assert missing_event.status_code == 404
    assert missing_operation.status_code == 404

    # 403 cross-workspace denial commits audit logs and closes sessions
    outsider = Principal(
        user_id="outsider",
        workspace_id=UUID("00000000-0000-0000-0000-000000000999"),
        roles=["admin"],
    )

    async def override_outsider() -> Principal:
        return outsider

    app.dependency_overrides[get_current_principal] = override_outsider

    denied_event = await client.get(f"/api/v1/stream/events/{event_id}")
    denied_operation = await client.get(f"/api/v1/stream/operations/{operation_id}")
    assert denied_event.status_code == 403
    assert denied_operation.status_code == 403

    async with session_factory() as session:
        audit_rows = list(
            (
                await session.execute(
                    select(AuditLog)
                    .where(AuditLog.action == "authorization.denied")
                    .order_by(AuditLog.created_at.asc())
                )
            ).scalars()
        )
        assert len(audit_rows) == 2
        assert {row.target_type for row in audit_rows} == {"event", "operation"}
        assert all(row.details["reason"] == "cross_workspace" for row in audit_rows)
