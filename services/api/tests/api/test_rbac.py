from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import Principal, get_current_principal
from app.domain.enums import BranchKind, EventKind, EventStatus, OperationStatus, Severity, UncertaintyLevel
from app.infrastructure.db.models import AuditLog, Event, Operation, ScenarioBranch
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
async def rbac_api_env() -> AsyncIterator[
    tuple[
        AsyncClient,
        async_sessionmaker[AsyncSession],
        dict[str, Principal],
        UUID,
        UUID,
        UUID,
        UUID,
        UUID,
    ]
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
            user_id="rbac-user",
            workspace_id=UUID("00000000-0000-0000-0000-00000000a001"),
            roles=["admin"],
        )
    }

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def override_principal() -> Principal:
        return principal_state["principal"]

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_current_principal] = override_principal

    local_event_id, local_branch_id, local_operation_id = await _seed_workspace_graph(
        session_factory,
        principal_state["principal"],
    )
    foreign_event_id, _, foreign_operation_id = await _seed_workspace_graph(
        session_factory,
        Principal(
            user_id="foreign-user",
            workspace_id=UUID("00000000-0000-0000-0000-00000000b001"),
            roles=["admin"],
        ),
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield (
            client,
            session_factory,
            principal_state,
            local_event_id,
            local_branch_id,
            local_operation_id,
            foreign_event_id,
            foreign_operation_id,
        )

    app.dependency_overrides.clear()
    await engine.dispose()


async def _seed_workspace_graph(
    session_factory: async_sessionmaker[AsyncSession],
    principal: Principal,
) -> tuple[UUID, UUID, UUID]:
    async with session_factory() as session:
        event_row = Event(
            workspace_id=principal.workspace_id,
            title=f"Event for {principal.user_id}",
            slug=f"event-{principal.user_id}",
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.MEDIUM,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by=principal.user_id,
        )
        session.add(event_row)
        await session.flush()

        branch_row = ScenarioBranch(
            event_id=event_row.id,
            branch_kind=BranchKind.BASE,
            name="Base branch",
            description="Seeded branch",
            branch_depth=0,
            is_primary=True,
            is_active=True,
            trigger_conditions={},
            invalidation_conditions={},
            time_window={},
            current_probability=1.0,
            current_confidence=0.5,
        )
        session.add(branch_row)

        operation_row = Operation(
            workspace_id=principal.workspace_id,
            kind="event_create",
            target_type="event",
            target_id=str(event_row.id),
            status=OperationStatus.ACCEPTED,
            stage="queued",
            progress=0,
            requested_by=principal.user_id,
            workflow_id=f"event-intake:{event_row.id}",
        )
        session.add(operation_row)

        await session.commit()
        return event_row.id, branch_row.id, operation_row.id


@pytest.mark.asyncio
async def test_researcher_cannot_modify_event_freeze(rbac_api_env) -> None:
    client, _, principal_state, event_id, _, _, _, _ = rbac_api_env
    principal_state["principal"] = Principal(
        user_id="rbac-researcher",
        workspace_id=UUID("00000000-0000-0000-0000-00000000a001"),
        roles=["researcher"],
    )

    response = await client.post(f"/api/v1/events/{event_id}/freeze", json={"reason": "unauthorized"})

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_risk_manager_can_modify_event_freeze(rbac_api_env) -> None:
    client, _, principal_state, event_id, _, _, _, _ = rbac_api_env
    principal_state["principal"] = Principal(
        user_id="rbac-risk-manager",
        workspace_id=UUID("00000000-0000-0000-0000-00000000a001"),
        roles=["risk_manager"],
    )

    response = await client.post(f"/api/v1/events/{event_id}/freeze", json={"reason": "authorized"})

    assert response.status_code == 202


@pytest.mark.asyncio
async def test_researcher_cannot_modify_branch(rbac_api_env) -> None:
    client, _, principal_state, event_id, branch_id, _, _, _ = rbac_api_env
    principal_state["principal"] = Principal(
        user_id="rbac-researcher",
        workspace_id=UUID("00000000-0000-0000-0000-00000000a001"),
        roles=["researcher"],
    )

    response = await client.patch(
        f"/api/v1/events/{event_id}/branches/{branch_id}",
        json={"name": "blocked branch rename"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_cross_workspace_event_read_is_forbidden_and_audited(rbac_api_env) -> None:
    client, session_factory, principal_state, _, _, _, foreign_event_id, _ = rbac_api_env
    principal_state["principal"] = Principal(
        user_id="rbac-admin",
        workspace_id=UUID("00000000-0000-0000-0000-00000000a001"),
        roles=["admin"],
    )

    response = await client.get(f"/api/v1/events/{foreign_event_id}")

    assert response.status_code == 403

    async with session_factory() as session:
        latest_denial = (
            await session.execute(select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(1))
        ).scalar_one()
        assert latest_denial.action == "authorization.denied"
        assert latest_denial.details["reason"] == "cross_workspace"
        assert latest_denial.details["target_type"] == "event"
        assert latest_denial.details["target_id"] == str(foreign_event_id)


@pytest.mark.asyncio
async def test_cross_workspace_operation_cancel_is_forbidden_and_audited(rbac_api_env) -> None:
    client, session_factory, principal_state, _, _, _, _, foreign_operation_id = rbac_api_env
    principal_state["principal"] = Principal(
        user_id="rbac-admin",
        workspace_id=UUID("00000000-0000-0000-0000-00000000a001"),
        roles=["admin"],
    )

    response = await client.post(f"/api/v1/operations/{foreign_operation_id}/cancel")

    assert response.status_code == 403

    async with session_factory() as session:
        latest_denial = (
            await session.execute(select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(1))
        ).scalar_one()
        assert latest_denial.action == "authorization.denied"
        assert latest_denial.details["reason"] == "cross_workspace"
        assert latest_denial.details["target_type"] == "operation"
        assert latest_denial.details["target_id"] == str(foreign_operation_id)
