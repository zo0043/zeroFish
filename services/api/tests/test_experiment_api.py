from __future__ import annotations

from collections.abc import AsyncIterator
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
async def experiment_api_env() -> AsyncIterator[tuple[AsyncClient, async_sessionmaker[AsyncSession], Principal]]:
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
        user_id="experiment-operator",
        workspace_id=UUID("00000000-0000-0000-0000-000000000444"),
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


async def _seed_event(
    session_factory: async_sessionmaker[AsyncSession],
    principal: Principal,
    *,
    slug: str,
) -> tuple[UUID, UUID, UUID]:
    from app.domain.enums import BranchKind, EventKind, EventStatus, Severity, UncertaintyLevel
    from app.infrastructure.db.models import Event, EventVersion, ScenarioBranch

    async with session_factory() as session:
        event = Event(
            workspace_id=principal.workspace_id,
            title=slug.replace("-", " ").title(),
            slug=slug,
            kind=EventKind.GEOPOLITICAL,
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
            change_summary="Created for experiment tests",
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
        return event.id, version.id, branch.id


@pytest.mark.asyncio
async def test_create_experiment_creates_branch_operation_audit_and_outbox(experiment_api_env) -> None:
    client, session_factory, principal = experiment_api_env
    event_id, version_id, primary_branch_id = await _seed_event(session_factory, principal, slug="ceasefire-risk")

    response = await client.post(
        f"/api/v1/events/{event_id}/experiments",
        headers={"Idempotency-Key": "experiment-run-1"},
        json={
            "base_version_id": str(version_id),
            "name": "Dollar squeeze what-if",
            "branch_probability_overrides": [
                {"branch_id": str(primary_branch_id), "probability": 0.35}
            ],
            "actor_overrides": [{"actor": "fed", "stance": "dovish"}],
            "group_state_overrides": [{"group_code": "macro_fast_money", "stance": "squeeze"}],
        },
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["event_id"] == str(event_id)
    assert payload["status"] == "accepted"
    assert payload["workflow_id"].startswith(f"experiment-run:{event_id}:")

    from app.domain.enums import OperationStatus
    from app.infrastructure.db.models import AuditLog, Operation, OutboxEvent, ScenarioBranch

    async with session_factory() as session:
        operation = (
            await session.execute(select(Operation).order_by(Operation.created_at.desc()).limit(1))
        ).scalar_one()
        assert operation.kind == "experiment_run"
        assert operation.target_type == "experiment"
        assert operation.status == OperationStatus.ACCEPTED
        assert operation.stage == "queued"
        assert operation.progress == 0
        assert operation.workflow_id == payload["workflow_id"]
        branches = list((await session.execute(select(ScenarioBranch).where(ScenarioBranch.event_id == event_id))).scalars())
        assert len(branches) == 1
        assert int(await session.scalar(select(func.count()).select_from(AuditLog)) or 0) == 0
        assert int(await session.scalar(select(func.count()).select_from(OutboxEvent)) or 0) == 0


@pytest.mark.asyncio
async def test_create_experiment_rejects_foreign_base_version(experiment_api_env) -> None:
    client, session_factory, principal = experiment_api_env
    event_id, _, _ = await _seed_event(session_factory, principal, slug="sanctions-escalation")
    _, foreign_version_id, _ = await _seed_event(session_factory, principal, slug="commodity-shock")

    response = await client.post(
        f"/api/v1/events/{event_id}/experiments",
        headers={"Idempotency-Key": "experiment-run-invalid"},
        json={"base_version_id": str(foreign_version_id), "name": "Invalid experiment"},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_experiment_is_idempotent_per_request_key(experiment_api_env) -> None:
    client, session_factory, principal = experiment_api_env
    event_id, version_id, _ = await _seed_event(session_factory, principal, slug="funding-fragility")

    request_body = {"base_version_id": str(version_id), "name": "Liquidity spiral scenario"}
    first = await client.post(
        f"/api/v1/events/{event_id}/experiments",
        headers={"Idempotency-Key": "experiment-run-repeat"},
        json=request_body,
    )
    second = await client.post(
        f"/api/v1/events/{event_id}/experiments",
        headers={"Idempotency-Key": "experiment-run-repeat"},
        json=request_body,
    )

    assert first.status_code == 202
    assert second.status_code == 202
    assert second.json()["operation_id"] == first.json()["operation_id"]

    from app.infrastructure.db.models import Operation, ScenarioBranch

    async with session_factory() as session:
        operations = list((await session.execute(select(Operation))).scalars())
        experiment_branches = list(
            (
                await session.execute(
                    select(ScenarioBranch).where(
                        ScenarioBranch.event_id == event_id,
                        ScenarioBranch.name == "Liquidity spiral scenario",
                    )
                )
            ).scalars()
        )
        assert len(operations) == 1
        assert len(experiment_branches) == 0


@pytest.mark.asyncio
async def test_create_experiment_starts_experiment_workflow(experiment_api_env, monkeypatch: pytest.MonkeyPatch) -> None:
    client, session_factory, principal = experiment_api_env
    event_id, version_id, primary_branch_id = await _seed_event(
        session_factory,
        principal,
        slug="workflow-experiment",
    )
    calls: list[dict[str, object]] = []

    class FakeWorkflowDispatcher:
        async def start_event_intake_workflow(self, **kwargs):
            raise AssertionError("intake should not be called")

        async def start_event_lifecycle_workflow(self, **kwargs):
            raise AssertionError("lifecycle bootstrap should not be called")

        async def start_event_replay_workflow(self, **kwargs):
            raise AssertionError("replay should not be called")

        async def start_event_experiment_workflow(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            workspace_id: UUID,
            base_version_id: UUID,
            parent_branch_id: UUID,
            name: str,
            branch_probability: float,
            experiment_payload: dict[str, object],
            triggered_by: str,
        ):
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_experiment_workflow_id

            calls.append(
                {
                    "event_id": str(event_id),
                    "operation_id": str(operation_id),
                    "workspace_id": str(workspace_id),
                    "base_version_id": str(base_version_id),
                    "parent_branch_id": str(parent_branch_id),
                    "name": name,
                    "branch_probability": branch_probability,
                    "experiment_payload": experiment_payload,
                    "triggered_by": triggered_by,
                }
            )
            return WorkflowStartResult(workflow_id=build_event_experiment_workflow_id(event_id, operation_id))

        async def signal_event_lifecycle_add_evidence(self, **kwargs):
            raise AssertionError("add evidence should not be called")

        async def signal_event_lifecycle_freeze(self, **kwargs):
            raise AssertionError("freeze should not be called")

        async def signal_event_lifecycle_resume(self, **kwargs):
            raise AssertionError("resume should not be called")

        async def signal_event_lifecycle_request_replay(self, **kwargs):
            raise AssertionError("request replay should not be called")

    monkeypatch.setattr(
        "app.application.core_records.get_workflow_dispatcher",
        lambda: FakeWorkflowDispatcher(),
    )

    response = await client.post(
        f"/api/v1/events/{event_id}/experiments",
        headers={"Idempotency-Key": "experiment-run-dispatch"},
        json={
            "base_version_id": str(version_id),
            "name": "Workflow experiment",
            "branch_probability_overrides": [
                {"branch_id": str(primary_branch_id), "probability": 0.42}
            ],
        },
    )

    assert response.status_code == 202
    payload = response.json()
    assert calls == [
        {
            "event_id": str(event_id),
            "operation_id": payload["operation_id"],
            "workspace_id": "00000000-0000-0000-0000-000000000444",
            "base_version_id": str(version_id),
            "parent_branch_id": str(primary_branch_id),
            "name": "Workflow experiment",
            "branch_probability": 0.42,
            "experiment_payload": {
                "base_version_id": str(version_id),
                "name": "Workflow experiment",
                "branch_probability_overrides": [
                    {"branch_id": str(primary_branch_id), "probability": 0.42}
                ],
                "actor_overrides": [],
                "group_state_overrides": [],
            },
            "triggered_by": "experiment-operator",
        }
    ]
