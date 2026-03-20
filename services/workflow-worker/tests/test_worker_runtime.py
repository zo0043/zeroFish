from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest


def test_worker_settings_default_to_shared_task_queue() -> None:
    from app.config import WorkerSettings
    from app.task_queue import EVENT_ENGINE_TASK_QUEUE

    settings = WorkerSettings()

    assert settings.temporal_task_queue == EVENT_ENGINE_TASK_QUEUE


def test_registered_workflows_cover_runtime_entrypoints() -> None:
    from app.main import get_registered_workflows

    names = [workflow_type.__name__ for workflow_type in get_registered_workflows()]

    assert names == [
        "EventIntakeWorkflow",
        "EventReplayWorkflow",
        "EventLifecycleWorkflow",
        "EventExperimentWorkflow",
    ]


def test_registered_activities_cover_runtime_entrypoints() -> None:
    from app.main import get_registered_activities

    names = [activity.__name__ for activity in get_registered_activities()]

    assert names == [
        "persist_baseline_snapshot",
        "create_primary_scenario_branch",
        "create_experiment_branch",
        "persist_event_state_change",
        "mark_operation_running",
        "mark_operation_succeeded",
        "mark_operation_failed",
        "mark_operation_cancelled",
        "create_initial_event_version",
        "create_replay_event_version",
        "emit_branch_updated",
        "emit_event_version_created",
        "emit_event_state_changed",
        "emit_operation_progress",
        "emit_operation_completed",
        "refresh_dashboard_projection",
        "refresh_workbench_projection",
        "handle_evidence_signal",
    ]


def test_begin_worker_trace_sets_runtime_context() -> None:
    from app.config import WorkerSettings
    from app.observability.tracing import begin_worker_trace, get_worker_trace_context, reset_worker_trace

    context, token = begin_worker_trace(
        WorkerSettings(
            temporal_task_queue="event-engine-tests",
        ),
        correlation_id="corr-123",
    )

    try:
        assert context.correlation_id == "corr-123"
        assert context.task_queue == "event-engine-tests"
        assert context.service_name == "workflow-worker"
        assert context.trace_id
        assert get_worker_trace_context() == context
    finally:
        reset_worker_trace(token)

    assert get_worker_trace_context() is None


@pytest.mark.asyncio
async def test_run_worker_builds_temporal_worker_and_starts_it(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import WorkerSettings
    from app import main
    from app.observability.tracing import WorkerTraceContext
    from app.observability.tracing import get_worker_trace_context

    captured: dict[str, Any] = {}

    async def fake_create_temporal_client(settings: WorkerSettings) -> object:
        captured["client_settings"] = settings
        captured["trace_context"] = get_worker_trace_context()
        return object()

    class FakeWorker:
        def __init__(
            self,
            client: object,
            *,
            task_queue: str,
            workflows: list[type],
            activities: list[Callable[..., object]],
        ) -> None:
            captured["client"] = client
            captured["task_queue"] = task_queue
            captured["workflows"] = [workflow_type.__name__ for workflow_type in workflows]
            captured["activities"] = activities

        async def run(self) -> None:
            captured["run_called"] = True

    monkeypatch.setattr(main, "create_temporal_client", fake_create_temporal_client)
    monkeypatch.setattr(main, "Worker", FakeWorker)

    settings = WorkerSettings(
        temporal_host="temporal.example:7233",
        temporal_namespace="unit-tests",
        temporal_task_queue="event-engine-tests",
        database_url="postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/event_engine",
        redis_url="redis://127.0.0.1:6379/0",
    )

    await main.run_worker(settings)

    assert captured["client_settings"] == settings
    trace_context = captured["trace_context"]
    assert isinstance(trace_context, WorkerTraceContext)
    assert trace_context.task_queue == "event-engine-tests"
    assert captured["task_queue"] == "event-engine-tests"
    assert captured["workflows"] == [
        "EventIntakeWorkflow",
        "EventReplayWorkflow",
        "EventLifecycleWorkflow",
        "EventExperimentWorkflow",
    ]
    assert [activity.__name__ for activity in captured["activities"]] == [
        "persist_baseline_snapshot",
        "create_primary_scenario_branch",
        "create_experiment_branch",
        "persist_event_state_change",
        "mark_operation_running",
        "mark_operation_succeeded",
        "mark_operation_failed",
        "mark_operation_cancelled",
        "create_initial_event_version",
        "create_replay_event_version",
        "emit_branch_updated",
        "emit_event_version_created",
        "emit_event_state_changed",
        "emit_operation_progress",
        "emit_operation_completed",
        "refresh_dashboard_projection",
        "refresh_workbench_projection",
        "handle_evidence_signal",
    ]
    assert captured["run_called"] is True
