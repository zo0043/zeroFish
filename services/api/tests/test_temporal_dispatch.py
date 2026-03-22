from __future__ import annotations

from uuid import UUID

import pytest


@pytest.mark.asyncio
async def test_temporal_client_reuses_single_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import Settings
    from app.infrastructure.temporal import client as temporal_client

    calls: list[tuple[str, str]] = []

    class FakeClient:
        pass

    async def fake_connect(target_host: str, *, namespace: str) -> FakeClient:
        calls.append((target_host, namespace))
        return FakeClient()

    monkeypatch.setattr(
        temporal_client,
        "get_settings",
        lambda: Settings(
            app_env="test",
            database_url="sqlite+aiosqlite:///:memory:",
            database_echo=False,
            outbox_relay_enabled=False,
            outbox_relay_poll_interval_seconds=1.0,
            outbox_relay_batch_limit=100,
            temporal_enabled=True,
            temporal_host="temporal.example:7233",
            temporal_namespace="unit-tests",
            temporal_task_queue="event-engine-tests",
            oidc_issuer_url=None,
            oidc_audience=None,
            oidc_client_id=None,
            oidc_client_secret=None,
            oidc_jwks_url=None,
            oidc_required=False,
            auth_allow_stub_principal=True,
            auth_session_cookie_name="zf_session",
            auth_session_secret="local-session-secret",
        ),
    )
    monkeypatch.setattr(temporal_client.Client, "connect", fake_connect)
    temporal_client.reset_temporal_client()

    first = await temporal_client.get_temporal_client()
    second = await temporal_client.get_temporal_client()

    assert first is second
    assert calls == [("temporal.example:7233", "unit-tests")]


def test_get_workflow_dispatcher_uses_temporal_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import Settings
    from app.infrastructure.temporal import dispatch

    monkeypatch.setattr(
        dispatch,
        "get_settings",
        lambda: Settings(
            app_env="test",
            database_url="sqlite+aiosqlite:///:memory:",
            database_echo=False,
            outbox_relay_enabled=False,
            outbox_relay_poll_interval_seconds=1.0,
            outbox_relay_batch_limit=100,
            temporal_enabled=True,
            temporal_host="temporal.example:7233",
            temporal_namespace="unit-tests",
            temporal_task_queue="event-engine-tests",
            oidc_issuer_url=None,
            oidc_audience=None,
            oidc_client_id=None,
            oidc_client_secret=None,
            oidc_jwks_url=None,
            oidc_required=False,
            auth_allow_stub_principal=True,
            auth_session_cookie_name="zf_session",
            auth_session_secret="local-session-secret",
        ),
    )

    dispatcher = dispatch.get_workflow_dispatcher()

    assert isinstance(dispatcher, dispatch.TemporalWorkflowDispatcher)


@pytest.mark.asyncio
async def test_temporal_dispatcher_starts_expected_workflows(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.infrastructure.temporal.dispatch import (
        TemporalWorkflowDispatcher,
        build_event_experiment_workflow_id,
        build_event_intake_workflow_id,
        build_event_replay_workflow_id,
    )

    monkeypatch.setattr("app.infrastructure.temporal.dispatch.ensure_correlation_id", lambda: "trace-temporal-001")

    event_id = UUID("00000000-0000-0000-0000-000000000111")
    operation_id = UUID("00000000-0000-0000-0000-000000000222")
    workspace_id = UUID("00000000-0000-0000-0000-000000000333")
    calls: list[dict[str, object]] = []

    class FakeHandle:
        def __init__(self, workflow_id: str, run_id: str) -> None:
            self.id = workflow_id
            self.first_execution_run_id = run_id

    class FakeClient:
        async def start_workflow(
            self,
            workflow: str,
            arg: dict[str, str],
            *,
            id: str,
            task_queue: str,
        ) -> FakeHandle:
            calls.append(
                {
                    "workflow": workflow,
                    "arg": arg,
                    "id": id,
                    "task_queue": task_queue,
                }
            )
            return FakeHandle(id, f"run-for-{workflow}")

    dispatcher = TemporalWorkflowDispatcher(
        client_factory=lambda: FakeClient(),
        task_queue="event-engine-tests",
    )

    intake = await dispatcher.start_event_intake_workflow(
        event_id=event_id,
        operation_id=operation_id,
        workspace_id=workspace_id,
        triggered_by="tester",
    )
    replay = await dispatcher.start_event_replay_workflow(
        event_id=event_id,
        operation_id=operation_id,
        workspace_id=workspace_id,
        reason_code="new_evidence",
        triggered_by="tester",
    )
    experiment = await dispatcher.start_event_experiment_workflow(
        event_id=event_id,
        operation_id=operation_id,
        workspace_id=workspace_id,
        base_version_id=operation_id,
        parent_branch_id=UUID("00000000-0000-0000-0000-000000000444"),
        name="Dollar squeeze what-if",
        branch_probability=0.35,
        experiment_payload={
            "base_version_id": str(operation_id),
            "name": "Dollar squeeze what-if",
        },
        triggered_by="tester",
    )

    assert intake.workflow_id == build_event_intake_workflow_id(event_id)
    assert intake.run_id == "run-for-event-intake"
    assert replay.workflow_id == build_event_replay_workflow_id(event_id, operation_id)
    assert replay.run_id == "run-for-event-replay"
    assert experiment.workflow_id == build_event_experiment_workflow_id(event_id, operation_id)
    assert experiment.run_id == "run-for-experiment-run"
    assert calls == [
        {
            "workflow": "event-intake",
            "arg": {
                "operation_id": str(operation_id),
                "event_id": str(event_id),
                "workspace_id": str(workspace_id),
                "triggered_by": "tester",
                "correlation_id": "trace-temporal-001",
            },
            "id": build_event_intake_workflow_id(event_id),
            "task_queue": "event-engine-tests",
        },
        {
            "workflow": "event-replay",
            "arg": {
                "operation_id": str(operation_id),
                "event_id": str(event_id),
                "workspace_id": str(workspace_id),
                "reason_code": "new_evidence",
                "triggered_by": "tester",
                "correlation_id": "trace-temporal-001",
            },
            "id": build_event_replay_workflow_id(event_id, operation_id),
            "task_queue": "event-engine-tests",
        },
        {
            "workflow": "experiment-run",
            "arg": {
                "operation_id": str(operation_id),
                "event_id": str(event_id),
                "workspace_id": str(workspace_id),
                "base_version_id": str(operation_id),
                "parent_branch_id": "00000000-0000-0000-0000-000000000444",
                "name": "Dollar squeeze what-if",
                "branch_probability": "0.35",
                "experiment_payload": "{\"base_version_id\": \"00000000-0000-0000-0000-000000000222\", \"name\": \"Dollar squeeze what-if\"}",
                "triggered_by": "tester",
                "correlation_id": "trace-temporal-001",
            },
            "id": build_event_experiment_workflow_id(event_id, operation_id),
            "task_queue": "event-engine-tests",
        },
    ]


@pytest.mark.asyncio
async def test_temporal_dispatcher_bootstraps_and_signals_lifecycle_workflow(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.infrastructure.temporal.dispatch import (
        TemporalWorkflowDispatcher,
        build_event_lifecycle_workflow_id,
    )

    monkeypatch.setattr("app.infrastructure.temporal.dispatch.ensure_correlation_id", lambda: "trace-temporal-002")

    event_id = UUID("00000000-0000-0000-0000-000000000111")
    operation_id = UUID("00000000-0000-0000-0000-000000000222")
    workspace_id = UUID("00000000-0000-0000-0000-000000000333")
    start_calls: list[dict[str, object]] = []
    signal_calls: list[dict[str, object]] = []

    class FakeHandle:
        def __init__(self, workflow_id: str, run_id: str) -> None:
            self.id = workflow_id
            self.first_execution_run_id = run_id

        async def signal(self, signal: str, arg: dict[str, object]) -> None:
            signal_calls.append(
                {
                    "workflow_id": self.id,
                    "signal": signal,
                    "arg": arg,
                }
            )

    class FakeClient:
        async def start_workflow(
            self,
            workflow: str,
            arg: dict[str, str],
            *,
            id: str,
            task_queue: str,
        ) -> FakeHandle:
            start_calls.append(
                {
                    "workflow": workflow,
                    "arg": arg,
                    "id": id,
                    "task_queue": task_queue,
                }
            )
            return FakeHandle(id, f"run-for-{workflow}")

        def get_workflow_handle(self, workflow_id: str) -> FakeHandle:
            return FakeHandle(workflow_id, "existing-run")

    dispatcher = TemporalWorkflowDispatcher(
        client_factory=lambda: FakeClient(),
        task_queue="event-engine-tests",
    )

    lifecycle = await dispatcher.start_event_lifecycle_workflow(
        event_id=event_id,
        workspace_id=workspace_id,
        triggered_by="tester",
    )
    add_evidence_workflow_id = await dispatcher.signal_event_lifecycle_add_evidence(
        event_id=event_id,
        operation_id=operation_id,
        evidence_ids=[operation_id],
        trigger_replay=True,
        triggered_by="tester",
    )
    freeze_workflow_id = await dispatcher.signal_event_lifecycle_freeze(
        event_id=event_id,
        operation_id=operation_id,
        reason="risk controls",
        triggered_by="tester",
    )
    resume_workflow_id = await dispatcher.signal_event_lifecycle_resume(
        event_id=event_id,
        operation_id=operation_id,
        reason="new clearance",
        triggered_by="tester",
    )
    replay_workflow_id = await dispatcher.signal_event_lifecycle_request_replay(
        event_id=event_id,
        operation_id=operation_id,
        reason_code="new_evidence",
        triggered_by="tester",
    )
    cancel_workflow_id = await dispatcher.signal_event_lifecycle_cancel_requested(
        event_id=event_id,
        operation_id=operation_id,
        triggered_by="tester",
    )

    assert lifecycle.workflow_id == build_event_lifecycle_workflow_id(event_id)
    assert lifecycle.run_id == "run-for-event-lifecycle"
    assert add_evidence_workflow_id == build_event_lifecycle_workflow_id(event_id)
    assert freeze_workflow_id == build_event_lifecycle_workflow_id(event_id)
    assert resume_workflow_id == build_event_lifecycle_workflow_id(event_id)
    assert replay_workflow_id == build_event_lifecycle_workflow_id(event_id)
    assert cancel_workflow_id == build_event_lifecycle_workflow_id(event_id)
    assert start_calls == [
        {
            "workflow": "event-lifecycle",
            "arg": {
                "event_id": str(event_id),
                "workspace_id": str(workspace_id),
                "triggered_by": "tester",
                "correlation_id": "trace-temporal-002",
            },
            "id": build_event_lifecycle_workflow_id(event_id),
            "task_queue": "event-engine-tests",
        }
    ]
    assert signal_calls == [
        {
            "workflow_id": build_event_lifecycle_workflow_id(event_id),
            "signal": "add_evidence",
            "arg": {
                "operation_id": str(operation_id),
                "evidence_ids": [str(operation_id)],
                "trigger_replay": True,
                "triggered_by": "tester",
                "correlation_id": "trace-temporal-002",
            },
        },
        {
            "workflow_id": build_event_lifecycle_workflow_id(event_id),
            "signal": "freeze_event",
            "arg": {
                "operation_id": str(operation_id),
                "reason": "risk controls",
                "triggered_by": "tester",
                "correlation_id": "trace-temporal-002",
            },
        },
        {
            "workflow_id": build_event_lifecycle_workflow_id(event_id),
            "signal": "resume_event",
            "arg": {
                "operation_id": str(operation_id),
                "reason": "new clearance",
                "triggered_by": "tester",
                "correlation_id": "trace-temporal-002",
            },
        },
        {
            "workflow_id": build_event_lifecycle_workflow_id(event_id),
            "signal": "request_replay",
            "arg": {
                "operation_id": str(operation_id),
                "reason_code": "new_evidence",
                "triggered_by": "tester",
                "correlation_id": "trace-temporal-002",
            },
        },
        {
            "workflow_id": build_event_lifecycle_workflow_id(event_id),
            "signal": "cancel_requested",
            "arg": {
                "operation_id": str(operation_id),
                "triggered_by": "tester",
                "correlation_id": "trace-temporal-002",
            },
        },
    ]


@pytest.mark.asyncio
async def test_temporal_dispatcher_cancels_workflow_by_id() -> None:
    from app.infrastructure.temporal.dispatch import TemporalWorkflowDispatcher

    cancel_calls: list[str] = []

    class FakeHandle:
        def __init__(self, workflow_id: str) -> None:
            self.id = workflow_id
            self.first_execution_run_id = "existing-run"

        async def signal(self, signal: str, arg: dict[str, object]) -> None:
            raise AssertionError(f"signal should not be called: {signal} {arg}")

        async def cancel(self) -> None:
            cancel_calls.append(self.id)

    class FakeClient:
        async def start_workflow(self, workflow: str, arg: dict[str, str], *, id: str, task_queue: str):
            raise AssertionError(f"start should not be called: {workflow} {arg} {id} {task_queue}")

        def get_workflow_handle(self, workflow_id: str) -> FakeHandle:
            return FakeHandle(workflow_id)

    dispatcher = TemporalWorkflowDispatcher(
        client_factory=lambda: FakeClient(),
        task_queue="event-engine-tests",
    )

    workflow_id = await dispatcher.cancel_workflow_execution("event-intake:00000000-0000-0000-0000-000000000111")

    assert workflow_id == "event-intake:00000000-0000-0000-0000-000000000111"
    assert cancel_calls == ["event-intake:00000000-0000-0000-0000-000000000111"]
