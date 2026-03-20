from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime, timezone
from uuid import UUID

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
async def rbac_api_env() -> AsyncIterator[tuple[AsyncClient, async_sessionmaker[AsyncSession], Principal]]:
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
        user_id="rbac-operator",
        workspace_id=UUID("00000000-0000-0000-0000-000000000321"),
        roles=["researcher"],
    )

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def override_principal() -> Principal:
        return principal

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_current_principal] = override_principal

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, session_factory, principal

    app.dependency_overrides.clear()
    await engine.dispose()


async def _seed_event_with_branch_and_audit(
    session_factory: async_sessionmaker[AsyncSession],
    principal: Principal,
) -> tuple[UUID, UUID]:
    from app.domain.enums import BranchKind, EventKind, EventStatus, Severity, UncertaintyLevel
    from app.infrastructure.db.models import AuditLog, Event, ScenarioBranch

    async with session_factory() as session:
        event = Event(
            workspace_id=principal.workspace_id,
            title="RBAC event",
            slug="rbac-event",
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.HIGH,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by=principal.user_id,
        )
        session.add(event)
        await session.flush()

        branch = ScenarioBranch(
            event_id=event.id,
            branch_kind=BranchKind.BASE,
            name="Base branch",
            description="Primary branch",
            branch_depth=0,
            is_primary=True,
            is_active=True,
            trigger_conditions={},
            invalidation_conditions={},
            time_window={},
            current_probability=0.7,
            current_confidence=0.6,
        )
        session.add(branch)
        await session.flush()

        session.add(
            AuditLog(
                workspace_id=principal.workspace_id,
                action="event.created",
                actor_type="user",
                actor_id=principal.user_id,
                target_type="event",
                target_id=str(event.id),
                details={"reason": "seed"},
                created_at=datetime(2026, 3, 18, 12, 0, tzinfo=timezone.utc),
            )
        )
        await session.commit()
        return event.id, branch.id


@pytest.mark.asyncio
async def test_researcher_can_create_branch(rbac_api_env) -> None:
    client, session_factory, principal = rbac_api_env
    event_id, _ = await _seed_event_with_branch_and_audit(session_factory, principal)

    response = await client.post(
        f"/api/v1/events/{event_id}/branches",
        json={
            "branch_kind": "escalation",
            "name": "Escalation case",
            "description": "More severe branch",
            "trigger_conditions": {},
            "invalidation_conditions": {},
            "time_window": {},
            "is_primary": False,
        },
    )

    assert response.status_code == 202


@pytest.mark.asyncio
async def test_portfolio_manager_cannot_create_branch(rbac_api_env) -> None:
    client, session_factory, principal = rbac_api_env
    event_id, _ = await _seed_event_with_branch_and_audit(session_factory, principal)

    async def override_principal() -> Principal:
        return Principal(
            user_id="pm-user",
            workspace_id=principal.workspace_id,
            roles=["portfolio_manager"],
        )

    app.dependency_overrides[get_current_principal] = override_principal

    response = await client.post(
        f"/api/v1/events/{event_id}/branches",
        json={
            "branch_kind": "tail",
            "name": "Forbidden branch",
            "description": "Should be forbidden",
            "trigger_conditions": {},
            "invalidation_conditions": {},
            "time_window": {},
            "is_primary": False,
        },
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_auditor_can_view_event_audit(rbac_api_env) -> None:
    client, session_factory, principal = rbac_api_env
    event_id, _ = await _seed_event_with_branch_and_audit(session_factory, principal)

    async def override_principal() -> Principal:
        return Principal(
            user_id="auditor-user",
            workspace_id=principal.workspace_id,
            roles=["auditor"],
        )

    app.dependency_overrides[get_current_principal] = override_principal

    response = await client.get(f"/api/v1/events/{event_id}/audit")

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_researcher_cannot_view_event_audit(rbac_api_env) -> None:
    client, session_factory, principal = rbac_api_env
    event_id, _ = await _seed_event_with_branch_and_audit(session_factory, principal)

    response = await client.get(f"/api/v1/events/{event_id}/audit")

    assert response.status_code == 403
