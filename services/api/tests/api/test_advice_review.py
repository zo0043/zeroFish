from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import Principal, get_current_principal
from app.domain.enums import AdviceType, EventKind, EventStatus, Horizon, OutputMode, ReviewStatus, Severity, UncertaintyLevel
from app.infrastructure.db.models import AdviceCard, AuditLog, Event, EventVersion, OutboxEvent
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
async def advice_review_env() -> AsyncIterator[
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
            user_id="risk-reviewer",
            workspace_id=UUID("00000000-0000-0000-0000-00000000c001"),
            roles=["risk_manager"],
        )
    }

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def override_principal() -> Principal:
        return principal_state["principal"]

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_current_principal] = override_principal

    local_advice_id = await _seed_advice(session_factory, principal_state["principal"])
    foreign_advice_id = await _seed_advice(
        session_factory,
        Principal(
            user_id="foreign-reviewer",
            workspace_id=UUID("00000000-0000-0000-0000-00000000d001"),
            roles=["risk_manager"],
        ),
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, session_factory, principal_state, local_advice_id, foreign_advice_id

    app.dependency_overrides.clear()
    await engine.dispose()


async def _seed_advice(session_factory: async_sessionmaker[AsyncSession], principal: Principal) -> UUID:
    async with session_factory() as session:
        event_row = Event(
            workspace_id=principal.workspace_id,
            title=f"Advice event {principal.user_id}",
            slug=f"advice-event-{principal.user_id}",
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.MEDIUM,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by=principal.user_id,
        )
        session.add(event_row)
        await session.flush()

        version_row = EventVersion(
            event_id=event_row.id,
            version_no=1,
            source_type="system",
            summary="seed",
            change_summary="seed advice",
            created_by=principal.user_id,
        )
        session.add(version_row)
        await session.flush()

        advice_row = AdviceCard(
            event_id=event_row.id,
            event_version_id=version_row.id,
            branch_id=None,
            output_mode=OutputMode.RESEARCH,
            advice_type=AdviceType.WATCH,
            title="Review this advice",
            thesis="Seeded thesis",
            time_window=Horizon.T1D,
            trigger_conditions={},
            exit_conditions={},
            invalidation_conditions={},
            major_risks=[],
            confidence=0.75,
            review_status=ReviewStatus.DRAFT,
        )
        session.add(advice_row)
        await session.commit()
        return advice_row.id


@pytest.mark.asyncio
async def test_approve_success_for_authorized_reviewer(advice_review_env) -> None:
    client, session_factory, principal_state, advice_id, _ = advice_review_env
    principal_state["principal"] = Principal(
        user_id="risk-reviewer",
        workspace_id=UUID("00000000-0000-0000-0000-00000000c001"),
        roles=["risk_manager"],
    )

    response = await client.post(
        f"/api/v1/advice/{advice_id}/approve",
        headers={"Idempotency-Key": "approve-advice-success"},
        json={"output_mode": "research", "comment": "Looks good"},
    )

    assert response.status_code == 200
    assert response.json()["review_status"] == "approved"

    async with session_factory() as session:
        advice = await session.get(AdviceCard, advice_id)
        assert advice is not None
        assert advice.review_status == ReviewStatus.APPROVED

        outbox_row = (
            await session.execute(select(OutboxEvent).order_by(OutboxEvent.created_at.desc(), OutboxEvent.id.desc()).limit(1))
        ).scalar_one()
        assert outbox_row.event_type.value == "advice.review.changed"
        assert outbox_row.aggregate_id == str(advice_id)
        assert outbox_row.payload["review_status"] == "approved"
        assert outbox_row.payload["triggered_by"] == "risk-reviewer"
        assert outbox_row.payload["comment"] == "Looks good"
        assert isinstance(outbox_row.payload.get("correlation_id"), str)
        assert outbox_row.payload["correlation_id"] != ""


@pytest.mark.asyncio
async def test_approve_forbidden_for_missing_review_permission_and_audited(advice_review_env) -> None:
    client, session_factory, principal_state, advice_id, _ = advice_review_env
    principal_state["principal"] = Principal(
        user_id="researcher",
        workspace_id=UUID("00000000-0000-0000-0000-00000000c001"),
        roles=["researcher"],
    )

    response = await client.post(
        f"/api/v1/advice/{advice_id}/approve",
        headers={"Idempotency-Key": "approve-advice-forbidden"},
        json={"output_mode": "research"},
    )

    assert response.status_code == 403

    async with session_factory() as session:
        denial = (
            await session.execute(select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(1))
        ).scalar_one()
        assert denial.action == "authorization.denied"
        assert denial.details["reason"] == "missing_permission"
        assert denial.details["target_type"] == "advice"
        assert denial.details["target_id"] == str(advice_id)


@pytest.mark.asyncio
async def test_approve_forbidden_for_cross_workspace_and_audited(advice_review_env) -> None:
    client, session_factory, principal_state, _, foreign_advice_id = advice_review_env
    principal_state["principal"] = Principal(
        user_id="admin",
        workspace_id=UUID("00000000-0000-0000-0000-00000000c001"),
        roles=["admin"],
    )

    response = await client.post(
        f"/api/v1/advice/{foreign_advice_id}/approve",
        headers={"Idempotency-Key": "approve-advice-cross-workspace"},
        json={"output_mode": "research"},
    )

    assert response.status_code == 403

    async with session_factory() as session:
        denial = (
            await session.execute(select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(1))
        ).scalar_one()
        assert denial.action == "authorization.denied"
        assert denial.details["reason"] == "cross_workspace"
        assert denial.details["target_type"] == "advice"
        assert denial.details["target_id"] == str(foreign_advice_id)
