from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, func, select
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
async def evidence_api_env() -> AsyncIterator[tuple[AsyncClient, async_sessionmaker[AsyncSession], Principal]]:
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
        user_id="analyst-01",
        workspace_id=UUID("00000000-0000-0000-0000-000000000111"),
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


async def _create_event_graph(
    session_factory: async_sessionmaker[AsyncSession],
    principal: Principal,
) -> tuple[UUID, UUID, UUID]:
    from app.domain.enums import BranchKind, EventKind, EventStatus, Severity, UncertaintyLevel
    from app.infrastructure.db.models import Event, EventVersion, ScenarioBranch

    async with session_factory() as session:
        event = Event(
            workspace_id=principal.workspace_id,
            title="Emergency tariff response",
            slug="emergency-tariff-response",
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
            change_summary="Created for attach-evidence tests",
            created_by=principal.user_id,
        )
        branch = ScenarioBranch(
            event_id=event.id,
            branch_kind=BranchKind.BASE,
            name="Base scenario",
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
        session.add_all([version, branch])
        await session.flush()

        event.latest_version_id = version.id
        event.current_primary_branch_id = branch.id
        await session.commit()
        return event.id, version.id, branch.id


async def _count_rows(session: AsyncSession, model) -> int:
    return int(await session.scalar(select(func.count()).select_from(model)) or 0)


@pytest.mark.asyncio
async def test_attach_evidence_accepts_manual_entries_and_persists_related_records(evidence_api_env) -> None:
    client, session_factory, principal = evidence_api_env
    event_id, version_id, _ = await _create_event_graph(session_factory, principal)

    response = await client.post(
        f"/api/v1/events/{event_id}/evidence",
        headers={"Idempotency-Key": "attach-evidence-manual-1"},
        json={
            "manual_entries": [
                {
                    "source_type": "manual_input",
                    "source_name": "analyst-note",
                    "title": "Desk note",
                    "source_url": "https://example.com/policy-note",
                    "content": "Officials signaled a faster path to tariff relief.",
                    "claim_text": "Policy path is becoming less restrictive.",
                }
            ],
            "trigger_replay": True,
        },
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["event_id"] == str(event_id)
    assert payload["status"] == "accepted"

    from app.domain.enums import OperationStatus
    from app.infrastructure.db.models import AuditLog, EvidenceClaim, EvidenceItem, Event, EventVersion, Operation, OutboxEvent

    async with session_factory() as session:
        assert await _count_rows(session, EvidenceItem) == 1
        assert await _count_rows(session, EvidenceClaim) == 1
        assert await _count_rows(session, AuditLog) == 1
        assert await _count_rows(session, Operation) == 1
        assert await _count_rows(session, OutboxEvent) == 0
        assert await _count_rows(session, EventVersion) == 1
        operation = (await session.execute(select(Operation))).scalar_one()
        event = (await session.execute(select(Event))).scalar_one()
        assert operation.status == OperationStatus.ACCEPTED
        assert operation.stage == "queued"
        assert operation.progress == 0
        assert event.latest_version_id == version_id

    audit_response = await client.get(f"/api/v1/events/{event_id}/audit")

    assert audit_response.status_code == 200
    audit_payload = audit_response.json()
    assert audit_payload["items"][0]["action"] == "event.evidence.attached"
    assert audit_payload["items"][0]["metadata"]["manual_entry_count"] == 1


@pytest.mark.asyncio
async def test_event_audit_supports_cursor_pagination(evidence_api_env) -> None:
    client, session_factory, principal = evidence_api_env
    event_id, _, _ = await _create_event_graph(session_factory, principal)

    from app.infrastructure.db.models import AuditLog

    base_time = datetime(2026, 3, 18, 12, 0, tzinfo=timezone.utc)
    async with session_factory() as session:
        session.add_all(
            [
                AuditLog(
                    workspace_id=principal.workspace_id,
                    action="event.created",
                    actor_type="user",
                    actor_id=principal.user_id,
                    target_type="event",
                    target_id=str(event_id),
                    details={"seq": 1},
                    created_at=base_time,
                ),
                AuditLog(
                    workspace_id=principal.workspace_id,
                    action="event.replayed",
                    actor_type="workflow",
                    actor_id="worker",
                    target_type="event",
                    target_id=str(event_id),
                    details={"seq": 2},
                    created_at=base_time + timedelta(minutes=1),
                ),
                AuditLog(
                    workspace_id=principal.workspace_id,
                    action="event.frozen",
                    actor_type="user",
                    actor_id=principal.user_id,
                    target_type="event",
                    target_id=str(event_id),
                    details={"seq": 3},
                    created_at=base_time + timedelta(minutes=2),
                ),
            ]
        )
        await session.commit()

    first_page = await client.get(f"/api/v1/events/{event_id}/audit", params={"limit": 2})

    assert first_page.status_code == 200
    first_payload = first_page.json()
    assert [item["action"] for item in first_payload["items"]] == ["event.frozen", "event.replayed"]
    assert first_payload["meta"]["has_more"] is True
    assert first_payload["meta"]["next_cursor"] is not None

    second_page = await client.get(
        f"/api/v1/events/{event_id}/audit",
        params={"limit": 2, "cursor": first_payload["meta"]["next_cursor"]},
    )

    assert second_page.status_code == 200
    second_payload = second_page.json()
    assert [item["action"] for item in second_payload["items"]] == ["event.created"]
    assert second_payload["meta"]["has_more"] is False
    assert second_payload["meta"]["next_cursor"] is None


@pytest.mark.asyncio
async def test_attach_evidence_can_link_existing_evidence_items_without_creating_new_item(evidence_api_env) -> None:
    client, session_factory, principal = evidence_api_env
    event_id, _, _ = await _create_event_graph(session_factory, principal)

    from app.domain.enums import EvidenceRiskFlag, EvidenceSourceType
    from app.infrastructure.db.models import EvidenceClaim, EvidenceItem, EventVersion

    async with session_factory() as session:
        existing_item = EvidenceItem(
            workspace_id=principal.workspace_id,
            source_type=EvidenceSourceType.RESEARCH,
            source_name="broker",
            external_id="note-001",
            source_url="https://example.com/research",
            title="Research note",
            content_hash="research-note-001",
            credibility_score=0.72,
            freshness_score=0.6,
            risk_flag=EvidenceRiskFlag.NORMAL,
        )
        session.add(existing_item)
        await session.commit()
        evidence_id = existing_item.id

    response = await client.post(
        f"/api/v1/events/{event_id}/evidence",
        headers={"Idempotency-Key": "attach-evidence-existing-1"},
        json={
            "evidence_ids": [str(evidence_id)],
            "trigger_replay": False,
        },
    )

    assert response.status_code == 202

    async with session_factory() as session:
        assert await _count_rows(session, EvidenceItem) == 1
        assert await _count_rows(session, EvidenceClaim) == 1
        assert await _count_rows(session, EventVersion) == 1


@pytest.mark.asyncio
async def test_attach_evidence_is_idempotent_per_idempotency_key(evidence_api_env) -> None:
    client, session_factory, principal = evidence_api_env
    event_id, _, _ = await _create_event_graph(session_factory, principal)

    request_body = {
        "manual_entries": [
            {
                "source_type": "manual_input",
                "source_name": "analyst-note",
                "title": "Replay candidate",
                "content": "Rate path assumptions were revised lower.",
            }
        ],
        "trigger_replay": True,
    }

    first = await client.post(
        f"/api/v1/events/{event_id}/evidence",
        headers={"Idempotency-Key": "attach-evidence-repeat"},
        json=request_body,
    )
    second = await client.post(
        f"/api/v1/events/{event_id}/evidence",
        headers={"Idempotency-Key": "attach-evidence-repeat"},
        json=request_body,
    )

    assert first.status_code == 202
    assert second.status_code == 202
    assert second.json()["operation_id"] == first.json()["operation_id"]

    from app.infrastructure.db.models import AuditLog, EvidenceClaim, EvidenceItem, EventVersion, OutboxEvent

    async with session_factory() as session:
        assert await _count_rows(session, EvidenceItem) == 1
        assert await _count_rows(session, EvidenceClaim) == 1
        assert await _count_rows(session, AuditLog) == 1
        assert await _count_rows(session, OutboxEvent) == 0
        assert await _count_rows(session, EventVersion) == 1


@pytest.mark.asyncio
async def test_attach_evidence_signals_lifecycle_workflow_when_replay_requested(
    evidence_api_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, session_factory, principal = evidence_api_env
    event_id, _, _ = await _create_event_graph(session_factory, principal)
    calls: list[dict[str, str | list[str]]] = []

    class FakeWorkflowDispatcher:
        async def start_event_intake_workflow(self, **kwargs):
            raise AssertionError("intake should not be called")

        async def start_event_lifecycle_workflow(self, **kwargs):
            raise AssertionError("lifecycle bootstrap should not be called")

        async def start_event_replay_workflow(self, **kwargs):
            raise AssertionError("event replay workflow should not be called directly")

        async def signal_event_lifecycle_add_evidence(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            evidence_ids: list[UUID],
            trigger_replay: bool,
            triggered_by: str,
        ) -> str:
            calls.append(
                {
                    "signal": "add_evidence",
                    "event_id": str(event_id),
                    "operation_id": str(operation_id),
                    "evidence_ids": [str(evidence_id) for evidence_id in evidence_ids],
                    "trigger_replay": trigger_replay,
                    "triggered_by": triggered_by,
                }
            )
            return f"event-lifecycle:{event_id}"

        async def signal_event_lifecycle_freeze(self, **kwargs):
            raise AssertionError("freeze should not be called")

        async def signal_event_lifecycle_resume(self, **kwargs):
            raise AssertionError("resume should not be called")

        async def signal_event_lifecycle_request_replay(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            reason_code: str,
            triggered_by: str,
        ) -> str:
            calls.append(
                {
                    "signal": "request_replay",
                    "event_id": str(event_id),
                    "operation_id": str(operation_id),
                    "reason_code": reason_code,
                    "triggered_by": triggered_by,
                }
            )
            return f"event-lifecycle:{event_id}"

    monkeypatch.setattr(
        "app.application.core_records.get_workflow_dispatcher",
        lambda: FakeWorkflowDispatcher(),
    )

    response = await client.post(
        f"/api/v1/events/{event_id}/evidence",
        headers={"Idempotency-Key": "attach-evidence-lifecycle-signal"},
        json={
            "manual_entries": [
                {
                    "source_type": "manual_input",
                    "source_name": "analyst-note",
                    "title": "Signal-driven replay",
                    "content": "New sanctions path is forcing a scenario refresh.",
                }
            ],
            "trigger_replay": True,
        },
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["workflow_id"] == f"event-lifecycle:{event_id}"
    assert len(calls) == 2
    assert calls[0] == {
        "signal": "add_evidence",
        "event_id": str(event_id),
        "operation_id": payload["operation_id"],
        "evidence_ids": calls[0]["evidence_ids"],
        "trigger_replay": True,
        "triggered_by": "analyst-01",
    }
    assert calls[1] == {
        "signal": "request_replay",
        "event_id": str(event_id),
        "operation_id": payload["operation_id"],
        "reason_code": "evidence_attached",
        "triggered_by": "analyst-01",
    }

    from app.domain.enums import OperationStatus
    from app.infrastructure.db.models import EventVersion, Operation

    async with session_factory() as session:
        operation = (await session.execute(select(Operation).where(Operation.id == UUID(payload["operation_id"])))).scalar_one()
        assert operation.workflow_id == f"event-lifecycle:{event_id}"
        assert operation.status == OperationStatus.ACCEPTED
        assert operation.stage == "queued"
        assert operation.progress == 0
        versions = list((await session.execute(select(EventVersion).where(EventVersion.event_id == event_id))).scalars())
        assert len(versions) == 1
