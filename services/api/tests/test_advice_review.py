from __future__ import annotations

from collections.abc import AsyncIterator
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
async def advice_review_env() -> AsyncIterator[tuple[AsyncClient, async_sessionmaker[AsyncSession], Principal, UUID]]:
    from app.infrastructure.db.base import Base
    from app.infrastructure.db import models as _models  # noqa: F401
    from app.domain.enums import AdviceType, EventKind, EventStatus, Horizon, OutputMode, ReviewStatus, Severity, UncertaintyLevel
    from app.infrastructure.db.models import AdviceCard, Event, EventVersion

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
        user_id="risk-user",
        workspace_id=UUID("00000000-0000-0000-0000-000000000654"),
        roles=["risk_manager"],
    )

    async with session_factory() as session:
        event_record = Event(
            workspace_id=principal.workspace_id,
            title="Advice review event",
            slug="advice-review-event",
            kind=EventKind.GEOPOLITICAL,
            status=EventStatus.ACTIVE,
            severity=Severity.CRITICAL,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by=principal.user_id,
        )
        session.add(event_record)
        await session.flush()

        version = EventVersion(
            event_id=event_record.id,
            version_no=1,
            source_type="system",
            summary="Advice review seed version",
            change_summary="Seeded for advice review RBAC tests",
            created_by=principal.user_id,
        )
        session.add(version)
        await session.flush()

        advice = AdviceCard(
            event_id=event_record.id,
            event_version_id=version.id,
            branch_id=None,
            advice_type=AdviceType.DEFENSE,
            output_mode=OutputMode.RESEARCH,
            title="Cut gross exposure",
            thesis="Reduce risk quickly",
            time_window=Horizon.T1D,
            trigger_conditions={},
            exit_conditions={},
            confidence=0.82,
            review_status=ReviewStatus.REVIEW_REQUIRED,
            major_risks=[],
            invalidation_conditions={},
        )
        session.add(advice)
        await session.commit()
        advice_id = advice.id

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    async def override_principal() -> Principal:
        return principal

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_current_principal] = override_principal

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, session_factory, principal, advice_id

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.asyncio
async def test_risk_manager_can_approve_advice(advice_review_env) -> None:
    client, _, _, advice_id = advice_review_env

    response = await client.post(
        f"/api/v1/advice/{advice_id}/approve",
        headers={"Idempotency-Key": "approve-advice-rbac"},
        json={"output_mode": "research", "comment": "Approved by risk."},
    )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_researcher_cannot_approve_advice(advice_review_env) -> None:
    client, _, principal, advice_id = advice_review_env

    async def override_principal() -> Principal:
        return Principal(
            user_id="research-user",
            workspace_id=principal.workspace_id,
            roles=["researcher"],
        )

    app.dependency_overrides[get_current_principal] = override_principal

    response = await client.post(
        f"/api/v1/advice/{advice_id}/approve",
        headers={"Idempotency-Key": "approve-advice-forbidden"},
        json={"output_mode": "research", "comment": "Should fail."},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_approve_advice_rejects_illegal_second_transition(advice_review_env) -> None:
    client, _, _, advice_id = advice_review_env

    first = await client.post(
        f"/api/v1/advice/{advice_id}/approve",
        headers={"Idempotency-Key": "approve-advice-initial"},
        json={"output_mode": "research", "comment": "Approved once."},
    )
    second = await client.post(
        f"/api/v1/advice/{advice_id}/approve",
        headers={"Idempotency-Key": "approve-advice-second"},
        json={"output_mode": "research", "comment": "Approved twice."},
    )

    assert first.status_code == 200
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_approve_advice_updates_status_and_writes_outbox(advice_review_env) -> None:
    client, session_factory, _, advice_id = advice_review_env

    response = await client.post(
        f"/api/v1/advice/{advice_id}/approve",
        headers={"Idempotency-Key": "approve-advice-outbox"},
        json={"output_mode": "research", "comment": "Approved with audit trail."},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["review_status"] == "approved"

    from app.domain.enums import OutboxEventType, ReviewStatus
    from app.infrastructure.db.models import AdviceCard, OutboxEvent

    async with session_factory() as session:
        advice = await session.get(AdviceCard, advice_id)
        assert advice is not None
        assert advice.review_status == ReviewStatus.APPROVED

        latest_outbox = (
            await session.execute(select(OutboxEvent).order_by(OutboxEvent.created_at.desc()).limit(1))
        ).scalar_one()
        assert latest_outbox.event_type == OutboxEventType.ADVICE_REVIEW_CHANGED
        assert latest_outbox.payload["advice_card_id"] == str(advice_id)
        assert latest_outbox.payload["review_status"] == "approved"
