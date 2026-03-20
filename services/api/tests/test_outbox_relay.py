from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from uuid import UUID, uuid4

import pytest
from sqlalchemy import event, select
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
async def relay_env() -> AsyncIterator[tuple[async_sessionmaker[AsyncSession], Principal]]:
    from app.infrastructure.db.base import Base
    from app.infrastructure.db import models as _models  # noqa: F401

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
        user_id="relay-operator",
        workspace_id=UUID("00000000-0000-0000-0000-000000000777"),
        roles=["admin"],
    )

    yield session_factory, principal
    await engine.dispose()


@pytest.mark.asyncio
async def test_outbox_relay_processes_messages_until_stopped(relay_env) -> None:
    session_factory, principal = relay_env

    from app.domain.enums import OutboxEventType
    from app.infrastructure.db.models import OutboxEvent
    from app.infrastructure.db.outbox_contracts import OperationCompletedPayload
    from app.infrastructure.db.repositories.outbox import OutboxRepository
    from app.infrastructure.outbox.relay import OutboxRelay
    from app.infrastructure.streaming.sse_bus import get_sse_bus

    operation_id = uuid4()
    bus = get_sse_bus()
    bus.reset()

    async with session_factory() as session:
        message = await OutboxRepository(session).enqueue(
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

    relay = OutboxRelay(session_factory, bus=bus, poll_interval_seconds=0.01)

    async with bus.subscribe_operation(operation_id) as queue:
        await relay.start()
        delivered = await asyncio.wait_for(queue.get(), timeout=1)
        await relay.stop()

    assert delivered.event == "operation.completed"
    assert delivered.id == str(message.id)
    assert delivered.data["operation_id"] == str(operation_id)

    async with session_factory() as session:
        stored = await session.get(OutboxEvent, message.id)
        assert stored is not None
        assert stored.published_at is not None
        assert stored.failed_at is None


@pytest.mark.asyncio
async def test_outbox_relay_stop_is_safe_before_start(relay_env) -> None:
    session_factory, _ = relay_env

    from app.infrastructure.outbox.relay import OutboxRelay
    from app.infrastructure.streaming.sse_bus import get_sse_bus

    relay = OutboxRelay(session_factory, bus=get_sse_bus(), poll_interval_seconds=0.01)
    await relay.stop()

    async with session_factory() as session:
        rows = list((await session.execute(select(1))).all())
        assert rows == [(1,)]


def test_outbox_contracts_include_structured_event_audit_payload() -> None:
    from app.domain.enums import OutboxEventType
    from app.infrastructure.db.outbox_contracts import OUTBOX_EVENT_PAYLOAD_TYPES, EventAuditLoggedPayload

    assert OUTBOX_EVENT_PAYLOAD_TYPES[OutboxEventType.EVENT_AUDIT_LOGGED] is EventAuditLoggedPayload

    payload = EventAuditLoggedPayload(
        event_id=UUID("00000000-0000-0000-0000-000000000111"),
        audit_log_id=UUID("00000000-0000-0000-0000-000000000222"),
        action="advice.review.changed",
        target_type="event",
        target_id="00000000-0000-0000-0000-000000000111",
        triggered_by="auditor-1",
    )

    dumped = payload.model_dump(mode="json")
    assert dumped == {
        "event_id": "00000000-0000-0000-0000-000000000111",
        "audit_log_id": "00000000-0000-0000-0000-000000000222",
        "action": "advice.review.changed",
        "target_type": "event",
        "target_id": "00000000-0000-0000-0000-000000000111",
        "triggered_by": "auditor-1",
    }
