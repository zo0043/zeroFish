from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from uuid import uuid4

import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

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
async def db_session() -> AsyncIterator[AsyncSession]:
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
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.fixture
def core_graph_factory() -> Callable[[AsyncSession], Awaitable[tuple[object, object, object]]]:
    async def factory(session: AsyncSession) -> tuple[object, object, object]:
        from app.domain.enums import (
            BranchKind,
            EventKind,
            EventStatus,
            Severity,
            UncertaintyLevel,
        )
        from app.infrastructure.db.models import Event, EventVersion, ScenarioBranch

        workspace_id = uuid4()
        event = Event(
            workspace_id=workspace_id,
            title="Policy shock",
            slug="policy-shock",
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.HIGH,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by="tester",
        )
        session.add(event)
        await session.flush()

        version = EventVersion(
            event_id=event.id,
            version_no=1,
            source_type="test",
            summary="Initial version",
            change_summary="Created for database tests",
            created_by="tester",
        )
        branch = ScenarioBranch(
            event_id=event.id,
            branch_kind=BranchKind.BASE,
            name="Base case",
            description="Primary branch for tests",
            branch_depth=0,
            is_primary=True,
            is_active=True,
            trigger_conditions={},
            invalidation_conditions={},
            time_window={},
            current_probability=0.65,
            current_confidence=0.55,
        )
        session.add_all([version, branch])
        await session.flush()

        event.latest_version_id = version.id
        event.current_primary_branch_id = branch.id
        await session.flush()

        return event, version, branch

    return factory
