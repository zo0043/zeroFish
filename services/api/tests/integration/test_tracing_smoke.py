from __future__ import annotations

from collections.abc import AsyncIterator
from uuid import UUID, uuid4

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
async def tracing_api_env() -> AsyncIterator[tuple[AsyncClient, Principal]]:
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
        user_id="trace-smoke-operator",
        workspace_id=UUID("00000000-0000-0000-0000-000000000777"),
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
        yield client, principal

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.asyncio
async def test_api_healthz_initializes_correlation_id_header(tracing_api_env) -> None:
    client, _ = tracing_api_env

    response = await client.get("/healthz")

    assert response.status_code == 200
    correlation_id = response.headers.get("X-Correlation-ID")
    assert correlation_id is not None
    assert len(correlation_id) == 32


@pytest.mark.asyncio
async def test_create_event_dispatch_reads_request_correlation_id(
    tracing_api_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _ = tracing_api_env
    captured: list[str] = []

    class FakeWorkflowDispatcher:
        async def start_event_intake_workflow(
            self,
            *,
            event_id: UUID,
            operation_id: UUID,
            workspace_id: UUID,
            triggered_by: str,
        ):
            from app.infrastructure.observability import get_correlation_id
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_intake_workflow_id

            del operation_id, workspace_id, triggered_by
            captured.append(get_correlation_id() or "")
            return WorkflowStartResult(workflow_id=build_event_intake_workflow_id(event_id))

        async def start_event_lifecycle_workflow(
            self,
            *,
            event_id: UUID,
            workspace_id: UUID,
            triggered_by: str,
        ):
            from app.infrastructure.observability import get_correlation_id
            from app.infrastructure.temporal.dispatch import WorkflowStartResult, build_event_lifecycle_workflow_id

            del workspace_id, triggered_by
            captured.append(get_correlation_id() or "")
            return WorkflowStartResult(workflow_id=build_event_lifecycle_workflow_id(event_id))

        async def start_event_replay_workflow(self, **kwargs):
            raise AssertionError(f"unexpected replay call: {kwargs}")

        async def start_event_experiment_workflow(self, **kwargs):
            raise AssertionError(f"unexpected experiment call: {kwargs}")

        async def signal_event_lifecycle_add_evidence(self, **kwargs):
            raise AssertionError(f"unexpected add evidence call: {kwargs}")

        async def signal_event_lifecycle_freeze(self, **kwargs):
            raise AssertionError(f"unexpected freeze call: {kwargs}")

        async def signal_event_lifecycle_resume(self, **kwargs):
            raise AssertionError(f"unexpected resume call: {kwargs}")

        async def signal_event_lifecycle_request_replay(self, **kwargs):
            raise AssertionError(f"unexpected request replay call: {kwargs}")

        async def signal_event_lifecycle_cancel_requested(self, **kwargs):
            raise AssertionError(f"unexpected cancel request call: {kwargs}")

        async def cancel_workflow_execution(self, workflow_id: str) -> str:
            raise AssertionError(f"unexpected cancel workflow call: {workflow_id}")

    monkeypatch.setattr(
        "app.application.core_records.get_workflow_dispatcher",
        lambda: FakeWorkflowDispatcher(),
    )

    response = await client.post(
        "/api/v1/events",
        headers={"Idempotency-Key": "trace-smoke-create-event", "X-Correlation-ID": "Trace-Smoke-001"},
        json={
            "title": "Tracing smoke",
            "kind": "policy",
            "initial_evidence_ids": [str(uuid4())],
        },
    )

    assert response.status_code == 202
    assert response.headers["X-Correlation-ID"] == "trace-smoke-001"
    assert captured == ["trace-smoke-001", "trace-smoke-001"]
