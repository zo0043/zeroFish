from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID, uuid4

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
async def workflow_api_env() -> AsyncIterator[tuple[AsyncClient, async_sessionmaker[AsyncSession], Principal]]:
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
        user_id="workflow-api-operator",
        workspace_id=UUID("00000000-0000-0000-0000-000000000888"),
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


@pytest.mark.asyncio
async def test_create_event_persists_generated_workflow_id(workflow_api_env) -> None:
    client, session_factory, _ = workflow_api_env

    response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "create-event-workflow-1"},
        json={
            "title": "Policy coordination stress test",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["event_id"] is not None
    assert payload["workflow_id"] == f"event-intake:{payload['event_id']}"

    from app.domain.enums import OperationStatus
    from app.infrastructure.db.models import Event, EventVersion, Operation, ScenarioBranch

    async with session_factory() as session:
        operation = (await session.execute(select(Operation))).scalar_one()
        event = (await session.execute(select(Event))).scalar_one()
        versions = list((await session.execute(select(EventVersion))).scalars())
        branches = list((await session.execute(select(ScenarioBranch))).scalars())
        assert operation.workflow_id == payload["workflow_id"]
        assert operation.status == OperationStatus.ACCEPTED
        assert operation.stage == "queued"
        assert operation.progress == 0
        assert event.latest_version_id is None
        assert event.current_primary_branch_id is None
        assert len(versions) == 0
        assert len(branches) == 0


@pytest.mark.asyncio
async def test_create_event_idempotency_reuses_same_workflow_id(workflow_api_env) -> None:
    client, session_factory, _ = workflow_api_env
    request = {
        "title": "Energy corridor disruption",
        "kind": "geopolitical",
        "initial_evidence_ids": [str(uuid4())],
    }

    first = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "create-event-workflow-repeat"},
        json=request,
    )
    second = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "create-event-workflow-repeat"},
        json=request,
    )

    assert first.status_code == 202
    assert second.status_code == 202
    assert second.json()["operation_id"] == first.json()["operation_id"]
    assert second.json()["workflow_id"] == first.json()["workflow_id"]

    from app.infrastructure.db.models import Operation

    async with session_factory() as session:
        operations = list((await session.execute(select(Operation))).scalars())
        assert len(operations) == 1


@pytest.mark.asyncio
async def test_get_operation_returns_current_status_for_created_event(workflow_api_env) -> None:
    client, _, _ = workflow_api_env

    create_response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "get-operation-after-create"},
        json={
            "title": "Operation status landing page",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )

    assert create_response.status_code == 202
    created = create_response.json()

    operation_response = await client.get(f"/api/v1/operations/{created['operation_id']}")

    assert operation_response.status_code == 200
    payload = operation_response.json()
    assert payload["id"] == created["operation_id"]
    assert payload["kind"] == "event_create"
    assert payload["target_type"] == "event"
    assert payload["target_id"] == created["event_id"]
    assert payload["workflow_id"] == created["workflow_id"]
    assert payload["status"] == "accepted"
    assert payload["stage"] == "queued"
    assert payload["progress"] == 0


@pytest.mark.asyncio
async def test_get_operation_rejects_cross_workspace_access(workflow_api_env) -> None:
    client, _, principal = workflow_api_env

    create_response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "get-operation-cross-workspace-create"},
        json={
            "title": "Cross workspace operation visibility",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )

    assert create_response.status_code == 202
    operation_id = create_response.json()["operation_id"]

    async def override_principal() -> Principal:
        return Principal(
            user_id="foreign-workspace-user",
            workspace_id=UUID("00000000-0000-0000-0000-000000000999"),
            roles=principal.roles,
        )

    app.dependency_overrides[get_current_principal] = override_principal

    response = await client.get(f"/api/v1/operations/{operation_id}")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_event_resource_returns_created_event_without_projection(workflow_api_env) -> None:
    client, _, _ = workflow_api_env

    create_response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "get-event-resource-after-create"},
        json={
            "title": "Projection bootstrap resource",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )

    assert create_response.status_code == 202
    created = create_response.json()

    event_response = await client.get(f"/api/v1/events/{created['event_id']}")

    assert event_response.status_code == 200
    payload = event_response.json()
    assert payload["id"] == created["event_id"]
    assert payload["title"] == "Projection bootstrap resource"
    assert payload["kind"] == "policy"
    assert payload["status"] == "active"
    assert payload["latest_version_id"] is None
    assert payload["current_primary_branch_id"] is None


@pytest.mark.asyncio
async def test_re_evaluate_event_persists_generated_workflow_id(workflow_api_env) -> None:
    client, session_factory, _ = workflow_api_env

    create_response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "create-event-before-replay"},
        json={
            "title": "Dollar funding squeeze",
            "kind": "composite",
            "initial_evidence_ids": [str(uuid4())],
        },
    )
    event_id = create_response.json()["event_id"]
    assert event_id is not None

    replay_response = await client.post(
        f"/api/v1/events/{event_id}/re-evaluate",
        headers={"Idempotency-Key": "replay-event-workflow-1"},
        json={"reason_code": "new_evidence", "evidence_ids": [], "force_rebuild_baseline": False},
    )

    assert replay_response.status_code == 202
    payload = replay_response.json()
    assert payload["event_id"] == event_id
    assert payload["workflow_id"].startswith(f"event-replay:{event_id}:")

    from app.domain.enums import OperationStatus
    from app.infrastructure.db.models import EventVersion, Operation

    async with session_factory() as session:
        operation = (
            await session.execute(
                select(Operation).where(Operation.kind == "event_replay").order_by(Operation.created_at.desc())
            )
        ).scalar_one()
        versions = list((await session.execute(select(EventVersion))).scalars())
        assert operation.workflow_id == payload["workflow_id"]
        assert operation.status == OperationStatus.ACCEPTED
        assert operation.stage == "queued"
        assert operation.progress == 0
        assert len(versions) == 0


@pytest.mark.asyncio
async def test_create_event_also_bootstraps_lifecycle_workflow(
    workflow_api_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _, _ = workflow_api_env
    lifecycle_calls: list[dict[str, str]] = []

    class FakeWorkflowDispatcher:
        async def start_event_intake_workflow(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            workspace_id: UUID,
            triggered_by: str,
        ):
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_intake_workflow_id

            return WorkflowStartResult(workflow_id=build_event_intake_workflow_id(event_id))

        async def start_event_lifecycle_workflow(
            self,
            *,
            event_id: UUID,
            workspace_id: UUID,
            triggered_by: str,
        ):
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_lifecycle_workflow_id

            lifecycle_calls.append(
                {
                    "event_id": str(event_id),
                    "workspace_id": str(workspace_id),
                    "triggered_by": triggered_by,
                }
            )
            return WorkflowStartResult(workflow_id=build_event_lifecycle_workflow_id(event_id))

        async def start_event_replay_workflow(self, **kwargs):
            raise AssertionError("replay should not be called")

        async def signal_event_lifecycle_freeze(self, **kwargs):
            raise AssertionError("freeze should not be called")

        async def signal_event_lifecycle_resume(self, **kwargs):
            raise AssertionError("resume should not be called")

        async def signal_event_lifecycle_request_replay(self, **kwargs):
            raise AssertionError("request replay should not be called")

        async def signal_event_lifecycle_add_evidence(self, **kwargs):
            raise AssertionError("add evidence should not be called")

    monkeypatch.setattr(
        "app.application.core_records.get_workflow_dispatcher",
        lambda: FakeWorkflowDispatcher(),
    )

    response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "create-event-lifecycle-bootstrap"},
        json={
            "title": "Reserve ratio surprise",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )

    assert response.status_code == 202
    payload = response.json()
    assert lifecycle_calls == [
        {
            "event_id": payload["event_id"],
            "workspace_id": "00000000-0000-0000-0000-000000000888",
            "triggered_by": "workflow-api-operator",
        }
    ]


@pytest.mark.asyncio
async def test_freeze_and_resume_signal_lifecycle_workflow(
    workflow_api_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, session_factory, _ = workflow_api_env
    calls: list[dict[str, str | None]] = []

    class FakeWorkflowDispatcher:
        async def start_event_intake_workflow(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            workspace_id: UUID,
            triggered_by: str,
        ):
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_intake_workflow_id

            return WorkflowStartResult(workflow_id=build_event_intake_workflow_id(event_id))

        async def start_event_lifecycle_workflow(
            self,
            *,
            event_id: UUID,
            workspace_id: UUID,
            triggered_by: str,
        ):
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_lifecycle_workflow_id

            return WorkflowStartResult(workflow_id=build_event_lifecycle_workflow_id(event_id))

        async def start_event_replay_workflow(self, **kwargs):
            raise AssertionError("replay should not be called")

        async def signal_event_lifecycle_freeze(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            reason: str | None,
            triggered_by: str,
        ) -> str:
            from app.infrastructure.temporal.dispatch import build_event_lifecycle_workflow_id

            calls.append(
                {
                    "signal": "freeze",
                    "event_id": str(event_id),
                    "operation_id": str(operation_id),
                    "reason": reason,
                    "triggered_by": triggered_by,
                }
            )
            return build_event_lifecycle_workflow_id(event_id)

        async def signal_event_lifecycle_resume(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            reason: str | None,
            triggered_by: str,
        ) -> str:
            from app.infrastructure.temporal.dispatch import build_event_lifecycle_workflow_id

            calls.append(
                {
                    "signal": "resume",
                    "event_id": str(event_id),
                    "operation_id": str(operation_id),
                    "reason": reason,
                    "triggered_by": triggered_by,
                }
            )
            return build_event_lifecycle_workflow_id(event_id)

        async def signal_event_lifecycle_request_replay(self, **kwargs):
            raise AssertionError("request replay should not be called")

        async def signal_event_lifecycle_add_evidence(self, **kwargs):
            raise AssertionError("add evidence should not be called")

    monkeypatch.setattr(
        "app.application.core_records.get_workflow_dispatcher",
        lambda: FakeWorkflowDispatcher(),
    )

    create_response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "freeze-resume-create"},
        json={
            "title": "Cross-border funding strain",
            "kind": "geopolitical",
            "initial_evidence_ids": [str(uuid4())],
        },
    )
    event_id = create_response.json()["event_id"]

    freeze_response = await client.post(
        f"/api/v1/events/{event_id}/freeze",
        json={"reason": "risk limits escalated"},
    )
    resume_response = await client.post(
        f"/api/v1/events/{event_id}/resume",
        json={"reason": "manual unfreeze"},
    )

    assert freeze_response.status_code == 202
    assert resume_response.status_code == 202
    assert freeze_response.json()["workflow_id"] == f"event-lifecycle:{event_id}"
    assert resume_response.json()["workflow_id"] == f"event-lifecycle:{event_id}"
    assert calls == [
        {
            "signal": "freeze",
            "event_id": event_id,
            "operation_id": freeze_response.json()["operation_id"],
            "reason": "risk limits escalated",
            "triggered_by": "workflow-api-operator",
        },
        {
            "signal": "resume",
            "event_id": event_id,
            "operation_id": resume_response.json()["operation_id"],
            "reason": "manual unfreeze",
            "triggered_by": "workflow-api-operator",
        },
    ]

    from app.domain.enums import EventStatus, OperationStatus
    from app.infrastructure.db.models import Event, EventStateTransition, Operation

    async with session_factory() as session:
        operations = list(
            (
                await session.execute(
                    select(Operation).where(Operation.kind.in_(("event_freeze", "event_resume")))
                )
            ).scalars()
        )
        event = (await session.execute(select(Event))).scalar_one()
        transitions = list((await session.execute(select(EventStateTransition))).scalars())
        assert event.status == EventStatus.ACTIVE
        assert len(transitions) == 1
        assert transitions[0].to_status == EventStatus.ACTIVE
        assert [operation.workflow_id for operation in operations] == [
            f"event-lifecycle:{event_id}",
            f"event-lifecycle:{event_id}",
        ]
        assert [operation.status for operation in operations] == [
            OperationStatus.ACCEPTED,
            OperationStatus.ACCEPTED,
        ]
        assert [operation.stage for operation in operations] == ["queued", "queued"]
        assert [operation.progress for operation in operations] == [0, 0]


@pytest.mark.asyncio
async def test_freeze_rejects_illegal_second_transition(workflow_api_env) -> None:
    client, _, _ = workflow_api_env

    create_response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "freeze-illegal-create"},
        json={
            "title": "Freeze illegal transition",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )

    assert create_response.status_code == 202
    event_id = create_response.json()["event_id"]

    first = await client.post(f"/api/v1/events/{event_id}/freeze")
    second = await client.post(f"/api/v1/events/{event_id}/freeze")

    assert first.status_code == 202
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_cancel_operation_writes_event_audit_and_completion_outbox(workflow_api_env) -> None:
    client, session_factory, _ = workflow_api_env

    create_response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "cancel-operation-create"},
        json={
            "title": "Operation cancel test",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )

    assert create_response.status_code == 202
    created = create_response.json()
    event_id = created["event_id"]
    operation_id = created["operation_id"]

    cancel_response = await client.post(f"/api/v1/operations/{operation_id}/cancel")

    assert cancel_response.status_code == 202
    cancel_payload = cancel_response.json()
    assert cancel_payload["operation_id"] == operation_id
    assert cancel_payload["event_id"] == event_id
    assert cancel_payload["workflow_id"] == created["workflow_id"]
    assert cancel_payload["status"] == "cancelled"

    audit_response = await client.get(f"/api/v1/events/{event_id}/audit")

    assert audit_response.status_code == 200
    audit_payload = audit_response.json()
    assert audit_payload["items"][0]["action"] == "operation.cancelled"
    assert audit_payload["items"][0]["metadata"]["operation_id"] == operation_id
    assert audit_payload["items"][0]["metadata"]["operation_kind"] == "event_create"

    from app.domain.enums import OperationStatus, OutboxEventType
    from app.infrastructure.db.models import Operation, OutboxEvent

    async with session_factory() as session:
        operation = await session.get(Operation, UUID(operation_id))
        assert operation is not None
        assert operation.status == OperationStatus.CANCELLED
        assert operation.stage == "cancelled"
        assert operation.progress == 0

        outbox_rows = list((await session.execute(select(OutboxEvent).order_by(OutboxEvent.created_at.asc()))).scalars())
        assert len(outbox_rows) == 1
        assert outbox_rows[0].event_type == OutboxEventType.OPERATION_COMPLETED
        assert outbox_rows[0].aggregate_type == "operation"
        assert outbox_rows[0].aggregate_id == operation_id
        assert outbox_rows[0].payload["operation_id"] == operation_id
        assert outbox_rows[0].payload["status"] == "cancelled"
        assert outbox_rows[0].payload["event_id"] == event_id


@pytest.mark.asyncio
async def test_cancel_operation_rejects_terminal_operation(workflow_api_env) -> None:
    client, _, _ = workflow_api_env

    create_response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "cancel-terminal-create"},
        json={
            "title": "Terminal cancel test",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )
    operation_id = create_response.json()["operation_id"]

    first_cancel = await client.post(f"/api/v1/operations/{operation_id}/cancel")
    second_cancel = await client.post(f"/api/v1/operations/{operation_id}/cancel")

    assert first_cancel.status_code == 202
    assert second_cancel.status_code == 409


@pytest.mark.asyncio
async def test_cancel_operation_requests_temporal_cancel_for_dedicated_workflow(
    workflow_api_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _, _ = workflow_api_env
    cancel_calls: list[str] = []

    class FakeWorkflowDispatcher:
        async def start_event_intake_workflow(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            workspace_id: UUID,
            triggered_by: str,
        ):
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_intake_workflow_id

            return WorkflowStartResult(workflow_id=build_event_intake_workflow_id(event_id))

        async def start_event_lifecycle_workflow(
            self,
            *,
            event_id: UUID,
            workspace_id: UUID,
            triggered_by: str,
        ):
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_lifecycle_workflow_id

            return WorkflowStartResult(workflow_id=build_event_lifecycle_workflow_id(event_id))

        async def start_event_replay_workflow(self, **kwargs):
            raise AssertionError(f"replay should not be called: {kwargs}")

        async def start_event_experiment_workflow(self, **kwargs):
            raise AssertionError(f"experiment should not be called: {kwargs}")

        async def signal_event_lifecycle_add_evidence(self, **kwargs):
            raise AssertionError(f"add evidence should not be called: {kwargs}")

        async def signal_event_lifecycle_freeze(self, **kwargs):
            raise AssertionError(f"freeze should not be called: {kwargs}")

        async def signal_event_lifecycle_resume(self, **kwargs):
            raise AssertionError(f"resume should not be called: {kwargs}")

        async def signal_event_lifecycle_request_replay(self, **kwargs):
            raise AssertionError(f"request replay should not be called: {kwargs}")

        async def cancel_workflow_execution(self, workflow_id: str) -> str:
            cancel_calls.append(workflow_id)
            return workflow_id

    monkeypatch.setattr(
        "app.application.core_records.get_workflow_dispatcher",
        lambda: FakeWorkflowDispatcher(),
    )

    create_response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "cancel-dedicated-create"},
        json={
            "title": "Dedicated workflow cancel test",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )
    operation_id = create_response.json()["operation_id"]
    workflow_id = create_response.json()["workflow_id"]

    cancel_response = await client.post(f"/api/v1/operations/{operation_id}/cancel")

    assert cancel_response.status_code == 202
    assert cancel_calls == [workflow_id]


@pytest.mark.asyncio
async def test_cancel_operation_does_not_cancel_shared_lifecycle_workflow(
    workflow_api_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _, _ = workflow_api_env
    cancel_calls: list[str] = []
    signal_calls: list[dict[str, str]] = []

    class FakeWorkflowDispatcher:
        async def start_event_intake_workflow(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            workspace_id: UUID,
            triggered_by: str,
        ):
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_intake_workflow_id

            return WorkflowStartResult(workflow_id=build_event_intake_workflow_id(event_id))

        async def start_event_lifecycle_workflow(
            self,
            *,
            event_id: UUID,
            workspace_id: UUID,
            triggered_by: str,
        ):
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_lifecycle_workflow_id

            return WorkflowStartResult(workflow_id=build_event_lifecycle_workflow_id(event_id))

        async def start_event_replay_workflow(self, **kwargs):
            raise AssertionError(f"replay should not be called: {kwargs}")

        async def start_event_experiment_workflow(self, **kwargs):
            raise AssertionError(f"experiment should not be called: {kwargs}")

        async def signal_event_lifecycle_freeze(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            reason: str | None,
            triggered_by: str,
        ) -> str:
            from app.infrastructure.temporal.dispatch import build_event_lifecycle_workflow_id

            del operation_id, reason, triggered_by
            return build_event_lifecycle_workflow_id(event_id)

        async def signal_event_lifecycle_add_evidence(self, **kwargs):
            raise AssertionError(f"add evidence should not be called: {kwargs}")

        async def signal_event_lifecycle_resume(self, **kwargs):
            raise AssertionError(f"resume should not be called: {kwargs}")

        async def signal_event_lifecycle_request_replay(self, **kwargs):
            raise AssertionError(f"request replay should not be called: {kwargs}")

        async def signal_event_lifecycle_cancel_requested(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            triggered_by: str,
        ) -> str:
            from app.infrastructure.temporal.dispatch import build_event_lifecycle_workflow_id

            signal_calls.append(
                {
                    "event_id": str(event_id),
                    "operation_id": str(operation_id),
                    "triggered_by": triggered_by,
                }
            )
            return build_event_lifecycle_workflow_id(event_id)

        async def cancel_workflow_execution(self, workflow_id: str) -> str:
            cancel_calls.append(workflow_id)
            return workflow_id

    monkeypatch.setattr(
        "app.application.core_records.get_workflow_dispatcher",
        lambda: FakeWorkflowDispatcher(),
    )

    create_response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "cancel-shared-create"},
        json={
            "title": "Shared lifecycle cancel test",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )
    event_id = create_response.json()["event_id"]

    freeze_response = await client.post(
        f"/api/v1/events/{event_id}/freeze",
        json={"reason": "shared workflow operation"},
    )
    freeze_operation_id = freeze_response.json()["operation_id"]

    cancel_response = await client.post(f"/api/v1/operations/{freeze_operation_id}/cancel")

    assert cancel_response.status_code == 202
    assert cancel_calls == []
    assert signal_calls == [
        {
            "event_id": event_id,
            "operation_id": freeze_operation_id,
            "triggered_by": "workflow-api-operator",
        }
    ]
