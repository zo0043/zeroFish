from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone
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
async def branch_api_env() -> AsyncIterator[tuple[AsyncClient, async_sessionmaker[AsyncSession], Principal]]:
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
        user_id="branch-operator",
        workspace_id=UUID("00000000-0000-0000-0000-000000000333"),
        roles=["admin"],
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


async def _seed_event_with_primary_branch(
    session_factory: async_sessionmaker[AsyncSession],
    principal: Principal,
    *,
    slug: str,
) -> tuple[UUID, UUID]:
    from app.domain.enums import BranchKind, EventKind, EventStatus, Severity, UncertaintyLevel
    from app.infrastructure.db.models import Event, EventVersion, ScenarioBranch

    async with session_factory() as session:
        event = Event(
            workspace_id=principal.workspace_id,
            title=slug.replace("-", " ").title(),
            slug=slug,
            kind=EventKind.POLICY,
            status=EventStatus.ACTIVE,
            severity=Severity.HIGH,
            uncertainty_level=UncertaintyLevel.HIGH,
            created_by=principal.user_id,
        )
        session.add(event)
        await session.flush()

        version = EventVersion(
            event_id=event.id,
            version_no=1,
            source_type="system",
            summary="Initial version",
            change_summary="Created for branch tests",
            created_by=principal.user_id,
        )
        branch = ScenarioBranch(
            event_id=event.id,
            branch_kind=BranchKind.BASE,
            name="Base scenario",
            description="Primary scenario",
            branch_depth=0,
            is_primary=True,
            is_active=True,
            trigger_conditions={},
            invalidation_conditions={},
            time_window={},
            current_probability=1.0,
            current_confidence=0.5,
        )
        session.add_all([version, branch])
        await session.flush()

        event.latest_version_id = version.id
        event.current_primary_branch_id = branch.id
        await session.commit()
        return event.id, branch.id


@pytest.mark.asyncio
async def test_create_primary_branch_replaces_existing_primary_and_writes_audit_outbox(branch_api_env) -> None:
    client, session_factory, principal = branch_api_env
    event_id, original_primary_id = await _seed_event_with_primary_branch(session_factory, principal, slug="rate-shock")

    response = await client.post(
        f"/api/v1/events/{event_id}/branches",
        json={
            "branch_kind": "escalation",
            "name": "Escalation case",
            "description": "More severe spillover",
            "trigger_conditions": {"policy": "surprise hike"},
            "invalidation_conditions": {},
            "time_window": {"start": "now"},
            "is_primary": True,
        },
    )

    assert response.status_code == 202

    from app.domain.enums import OutboxEventType
    from app.infrastructure.db.models import AuditLog, Event, OutboxEvent, ScenarioBranch

    async with session_factory() as session:
        event = await session.get(Event, event_id)
        assert event is not None
        assert event.current_primary_branch_id is not None
        assert event.current_primary_branch_id != original_primary_id

        branches = list((await session.execute(select(ScenarioBranch).where(ScenarioBranch.event_id == event_id))).scalars())
        primary_ids = [branch.id for branch in branches if branch.is_primary]
        assert primary_ids == [event.current_primary_branch_id]

        latest_audit = (
            await session.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(1))
        ).scalar_one()
        assert latest_audit.action == "branch.created"

        latest_outbox = (
            await session.execute(select(OutboxEvent).order_by(OutboxEvent.created_at.desc()).limit(1))
        ).scalar_one()
        assert latest_outbox.event_type == OutboxEventType.BRANCH_UPDATED


@pytest.mark.asyncio
async def test_create_branch_rejects_parent_from_other_event(branch_api_env) -> None:
    client, session_factory, principal = branch_api_env
    event_id, _ = await _seed_event_with_primary_branch(session_factory, principal, slug="inflation-spike")
    _, foreign_branch_id = await _seed_event_with_primary_branch(session_factory, principal, slug="oil-disruption")

    response = await client.post(
        f"/api/v1/events/{event_id}/branches",
        json={
            "parent_branch_id": str(foreign_branch_id),
            "branch_kind": "tail",
            "name": "Invalid child",
            "description": "Should fail",
            "trigger_conditions": {},
            "invalidation_conditions": {},
            "time_window": {},
            "is_primary": False,
        },
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_branch_promotes_primary_and_writes_branch_updated_records(branch_api_env) -> None:
    client, session_factory, principal = branch_api_env
    event_id, original_primary_id = await _seed_event_with_primary_branch(session_factory, principal, slug="funding-stress")

    create_response = await client.post(
        f"/api/v1/events/{event_id}/branches",
        json={
            "branch_kind": "delayed",
            "name": "Delayed impact",
            "description": "Shock delayed by policy support",
            "trigger_conditions": {},
            "invalidation_conditions": {},
            "time_window": {},
            "is_primary": False,
        },
    )
    assert create_response.status_code == 202

    from app.domain.enums import OutboxEventType
    from app.infrastructure.db.models import AuditLog, Event, OutboxEvent, ScenarioBranch

    async with session_factory() as session:
        branch = (
            await session.execute(
                select(ScenarioBranch)
                .where(ScenarioBranch.event_id == event_id, ScenarioBranch.id != original_primary_id)
                .order_by(ScenarioBranch.created_at.desc())
            )
        ).scalar_one()
        branch_id = branch.id

    update_response = await client.patch(
        f"/api/v1/events/{event_id}/branches/{branch_id}",
        json={"is_primary": True, "name": "Delayed impact promoted"},
    )

    assert update_response.status_code == 200
    payload = update_response.json()
    assert payload["id"] == str(branch_id)
    assert payload["is_primary"] is True

    async with session_factory() as session:
        event = await session.get(Event, event_id)
        assert event is not None
        assert event.current_primary_branch_id == branch_id

        branches = list((await session.execute(select(ScenarioBranch).where(ScenarioBranch.event_id == event_id))).scalars())
        assert [branch.id for branch in branches if branch.is_primary] == [branch_id]

        audit_logs = list((await session.execute(select(AuditLog).order_by(AuditLog.created_at.desc()))).scalars())
        assert any(
            log.action == "branch.updated" and log.details["branch_id"] == str(branch_id) for log in audit_logs
        )

        latest_outbox = (
            await session.execute(select(OutboxEvent).order_by(OutboxEvent.created_at.desc()).limit(1))
        ).scalar_one()
        assert latest_outbox.event_type == OutboxEventType.BRANCH_UPDATED


@pytest.mark.asyncio
async def test_list_event_versions_supports_cursor_pagination(branch_api_env) -> None:
    client, session_factory, principal = branch_api_env
    event_id, _ = await _seed_event_with_primary_branch(session_factory, principal, slug="version-pagination")

    from app.infrastructure.db.models import Event, EventVersion

    async with session_factory() as session:
        event = await session.get(Event, event_id)
        assert event is not None

        version_two = EventVersion(
            event_id=event_id,
            version_no=2,
            source_type="system",
            summary="Replay version 2",
            change_summary="Second version for pagination",
            created_by=principal.user_id,
        )
        version_three = EventVersion(
            event_id=event_id,
            version_no=3,
            source_type="system",
            summary="Replay version 3",
            change_summary="Third version for pagination",
            created_by=principal.user_id,
        )
        session.add_all([version_two, version_three])
        await session.flush()
        event.latest_version_id = version_three.id
        await session.commit()

    first_page = await client.get(f"/api/v1/events/{event_id}/versions", params={"limit": 2})

    assert first_page.status_code == 200
    first_payload = first_page.json()
    assert [item["version_no"] for item in first_payload["items"]] == [3, 2]
    assert first_payload["meta"]["has_more"] is True
    assert first_payload["meta"]["next_cursor"] is not None

    second_page = await client.get(
        f"/api/v1/events/{event_id}/versions",
        params={"limit": 2, "cursor": first_payload["meta"]["next_cursor"]},
    )

    assert second_page.status_code == 200
    second_payload = second_page.json()
    assert [item["version_no"] for item in second_payload["items"]] == [1]
    assert second_payload["meta"]["has_more"] is False
    assert second_payload["meta"]["next_cursor"] is None


@pytest.mark.asyncio
async def test_list_events_supports_cursor_pagination(branch_api_env) -> None:
    client, session_factory, principal = branch_api_env

    from app.domain.enums import EventKind, EventStatus, Severity, UncertaintyLevel
    from app.infrastructure.db.models import Event

    base_time = datetime(2026, 3, 18, 8, 0, tzinfo=timezone.utc)
    async with session_factory() as session:
        session.add_all(
            [
                Event(
                    workspace_id=principal.workspace_id,
                    title="Oldest event",
                    slug="oldest-event",
                    kind=EventKind.POLICY,
                    status=EventStatus.ACTIVE,
                    severity=Severity.MEDIUM,
                    uncertainty_level=UncertaintyLevel.HIGH,
                    created_by=principal.user_id,
                    updated_at=base_time,
                ),
                Event(
                    workspace_id=principal.workspace_id,
                    title="Middle event",
                    slug="middle-event",
                    kind=EventKind.POLICY,
                    status=EventStatus.ACTIVE,
                    severity=Severity.MEDIUM,
                    uncertainty_level=UncertaintyLevel.HIGH,
                    created_by=principal.user_id,
                    updated_at=base_time + timedelta(minutes=1),
                ),
                Event(
                    workspace_id=principal.workspace_id,
                    title="Newest event",
                    slug="newest-event",
                    kind=EventKind.POLICY,
                    status=EventStatus.ACTIVE,
                    severity=Severity.MEDIUM,
                    uncertainty_level=UncertaintyLevel.HIGH,
                    created_by=principal.user_id,
                    updated_at=base_time + timedelta(minutes=2),
                ),
            ]
        )
        await session.commit()

    first_page = await client.get("/api/v1/events", params={"limit": 2})

    assert first_page.status_code == 200
    first_payload = first_page.json()
    assert [item["title"] for item in first_payload["items"]] == ["Newest event", "Middle event"]
    assert first_payload["meta"]["has_more"] is True
    assert first_payload["meta"]["next_cursor"] is not None

    second_page = await client.get(
        "/api/v1/events",
        params={"limit": 2, "cursor": first_payload["meta"]["next_cursor"]},
    )

    assert second_page.status_code == 200
    second_payload = second_page.json()
    assert [item["title"] for item in second_payload["items"]] == ["Oldest event"]
    assert second_payload["meta"]["has_more"] is False
    assert second_payload["meta"]["next_cursor"] is None


@pytest.mark.asyncio
async def test_event_timeline_supports_cursor_pagination(branch_api_env) -> None:
    client, session_factory, principal = branch_api_env
    event_id, _ = await _seed_event_with_primary_branch(session_factory, principal, slug="timeline-pagination")

    from app.domain.enums import EventStatus
    from app.infrastructure.db.models import Event, EventStateTransition, EventVersion

    base_time = datetime(2026, 3, 18, 10, 0, tzinfo=timezone.utc)
    async with session_factory() as session:
        event = await session.get(Event, event_id)
        assert event is not None

        versions = list(
            (
                await session.execute(
                    select(EventVersion).where(EventVersion.event_id == event_id).order_by(EventVersion.version_no.asc())
                )
            ).scalars()
        )
        versions[0].created_at = base_time + timedelta(minutes=1)

        version_two = EventVersion(
            event_id=event_id,
            version_no=2,
            source_type="system",
            summary="Replay version",
            change_summary="Timeline pagination version",
            created_by=principal.user_id,
            created_at=base_time + timedelta(minutes=3),
        )
        transition = EventStateTransition(
            event_id=event_id,
            from_status=EventStatus.TRIAGED,
            to_status=EventStatus.ACTIVE,
            reason_code="initial_triage",
            reason_text="Timeline pagination state change",
            actor_type="user",
            actor_id=principal.user_id,
            created_at=base_time + timedelta(minutes=2),
        )
        session.add_all([version_two, transition])
        await session.flush()
        event.latest_version_id = version_two.id
        await session.commit()

    first_page = await client.get(f"/api/v1/events/{event_id}/timeline", params={"limit": 2})

    assert first_page.status_code == 200
    first_payload = first_page.json()
    assert [item["entry_type"] for item in first_payload["items"]] == ["version_created", "state_changed"]
    assert first_payload["meta"]["has_more"] is True
    assert first_payload["meta"]["next_cursor"] is not None

    second_page = await client.get(
        f"/api/v1/events/{event_id}/timeline",
        params={"limit": 2, "cursor": first_payload["meta"]["next_cursor"]},
    )

    assert second_page.status_code == 200
    second_payload = second_page.json()
    assert [item["entry_type"] for item in second_payload["items"]] == ["version_created"]
    assert second_payload["meta"]["has_more"] is False
    assert second_payload["meta"]["next_cursor"] is None
