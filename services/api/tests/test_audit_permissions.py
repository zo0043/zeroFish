from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime, timezone
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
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
async def audit_api_env() -> AsyncIterator[tuple[AsyncClient, Principal, UUID]]:
    from app.infrastructure.db.base import Base
    from app.infrastructure.db import models as _models  # noqa: F401
    from app.domain.enums import EventKind, EventStatus, Severity, UncertaintyLevel
    from app.infrastructure.db.models import AuditLog, Event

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
        user_id="audit-user",
        workspace_id=UUID("00000000-0000-0000-0000-000000000777"),
        roles=["auditor"],
    )

    async with session_factory() as session:
        event_record = Event(
            workspace_id=principal.workspace_id,
            title="Audit event",
            slug="audit-event",
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.HIGH,
            uncertainty_level=UncertaintyLevel.MEDIUM,
            created_by=principal.user_id,
        )
        session.add(event_record)
        await session.flush()
        session.add(
            AuditLog(
                workspace_id=principal.workspace_id,
                action="event.created",
                actor_type="user",
                actor_id=principal.user_id,
                target_type="event",
                target_id=str(event_record.id),
                details={"source": "seed"},
                created_at=datetime(2026, 3, 18, 12, 0, tzinfo=timezone.utc),
            )
        )
        await session.commit()
        event_id = event_record.id

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def override_principal() -> Principal:
        return principal

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_current_principal] = override_principal

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, principal, event_id

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.asyncio
async def test_auditor_can_view_audit_entries(audit_api_env) -> None:
    client, _, event_id = audit_api_env

    response = await client.get(f"/api/v1/events/{event_id}/audit")

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_portfolio_manager_cannot_view_audit_entries(audit_api_env) -> None:
    client, principal, event_id = audit_api_env

    async def override_principal() -> Principal:
        return Principal(
            user_id="pm-audit-user",
            workspace_id=principal.workspace_id,
            roles=["portfolio_manager"],
        )

    app.dependency_overrides[get_current_principal] = override_principal

    response = await client.get(f"/api/v1/events/{event_id}/audit")

    assert response.status_code == 403
