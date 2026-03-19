from __future__ import annotations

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


@pytest.mark.asyncio
async def test_run_worker_builds_temporal_worker_and_starts_it(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import WorkerSettings
    from app import main

    captured: dict[str, object] = {}

    async def fake_create_temporal_client(settings: WorkerSettings) -> object:
        captured["client_settings"] = settings
        return object()

    class FakeWorker:
        def __init__(
            self,
            client: object,
            *,
            task_queue: str,
            workflows: list[type],
            activities: list[object],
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
