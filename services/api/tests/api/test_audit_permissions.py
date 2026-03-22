from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime, timezone
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import Principal, get_current_principal
from app.domain.enums import EventKind, EventStatus, Severity, UncertaintyLevel
from app.infrastructure.db.models import AuditLog, Event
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
async def audit_permissions_env() -> AsyncIterator[
    tuple[AsyncClient, async_sessionmaker[AsyncSession], dict[str, Principal], UUID, UUID]
]:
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
    principal_state = {
        "principal": Principal(
            user_id="audit-reader",
            workspace_id=UUID("00000000-0000-0000-0000-00000000e001"),
            roles=["auditor"],
        )
    }

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def override_principal() -> Principal:
        return principal_state["principal"]

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_current_principal] = override_principal

    local_event_id = await _seed_event_with_audit(session_factory, principal_state["principal"])
    foreign_event_id = await _seed_event_with_audit(
        session_factory,
        Principal(
            user_id="foreign-auditor",
            workspace_id=UUID("00000000-0000-0000-0000-00000000f001"),
            roles=["auditor"],
        ),
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, session_factory, principal_state, local_event_id, foreign_event_id

    app.dependency_overrides.clear()
    await engine.dispose()


async def _seed_event_with_audit(session_factory: async_sessionmaker[AsyncSession], principal: Principal) -> UUID:
    async with session_factory() as session:
        event_row = Event(
            workspace_id=principal.workspace_id,
            title=f"Audit event {principal.user_id}",
            slug=f"audit-event-{principal.user_id}",
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.MEDIUM,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by=principal.user_id,
        )
        session.add(event_row)
        await session.flush()

        session.add(
            AuditLog(
                workspace_id=principal.workspace_id,
                action="event.created",
                actor_type="user",
                actor_id=principal.user_id,
                target_type="event",
                target_id=str(event_row.id),
                details={"seed": True},
                created_at=datetime(2026, 3, 18, 12, 0, tzinfo=timezone.utc),
            )
        )
        await session.commit()
        return event_row.id


@pytest.mark.asyncio
async def test_audit_read_success_for_authorized_role(audit_permissions_env) -> None:
    client, _, principal_state, event_id, _ = audit_permissions_env
    principal_state["principal"] = Principal(
        user_id="audit-reader",
        workspace_id=UUID("00000000-0000-0000-0000-00000000e001"),
        roles=["auditor"],
    )

    response = await client.get(f"/api/v1/events/{event_id}/audit")

    assert response.status_code == 200
    assert response.json()["items"][0]["action"] == "event.created"


@pytest.mark.asyncio
async def test_audit_read_forbidden_for_missing_permission_and_audited(audit_permissions_env) -> None:
    client, session_factory, principal_state, event_id, _ = audit_permissions_env
    principal_state["principal"] = Principal(
        user_id="researcher",
        workspace_id=UUID("00000000-0000-0000-0000-00000000e001"),
        roles=["researcher"],
    )

    response = await client.get(f"/api/v1/events/{event_id}/audit")

    assert response.status_code == 403

    async with session_factory() as session:
        denial = (
            await session.execute(select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(1))
        ).scalar_one()
        assert denial.action == "authorization.denied"
        assert denial.details["reason"] == "missing_permission"
        assert denial.details["required_permission"] == "view_audit"
        assert denial.details["target_type"] == "event"
        assert denial.details["target_id"] == str(event_id)


@pytest.mark.asyncio
async def test_audit_read_forbidden_for_cross_workspace_and_audited(audit_permissions_env) -> None:
    client, session_factory, principal_state, _, foreign_event_id = audit_permissions_env
    principal_state["principal"] = Principal(
        user_id="admin",
        workspace_id=UUID("00000000-0000-0000-0000-00000000e001"),
        roles=["admin"],
    )

    response = await client.get(f"/api/v1/events/{foreign_event_id}/audit")

    assert response.status_code == 403

    async with session_factory() as session:
        denial = (
            await session.execute(select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(1))
        ).scalar_one()
        assert denial.action == "authorization.denied"
        assert denial.details["reason"] == "cross_workspace"
        assert denial.details["required_permission"] == "view_audit"
        assert denial.details["target_type"] == "event"
        assert denial.details["target_id"] == str(foreign_event_id)
