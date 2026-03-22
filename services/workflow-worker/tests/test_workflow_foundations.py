from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID

import pytest


def test_workflow_ids_follow_stable_naming_scheme() -> None:
    from app.workflow_ids import (
        build_event_experiment_workflow_id,
        build_event_intake_workflow_id,
        build_event_lifecycle_workflow_id,
        build_event_replay_workflow_id,
    )

    event_id = UUID("00000000-0000-0000-0000-000000000111")
    operation_id = UUID("00000000-0000-0000-0000-000000000222")

    assert build_event_intake_workflow_id(event_id) == "event-intake:00000000-0000-0000-0000-000000000111"
    assert build_event_lifecycle_workflow_id(event_id) == (
        "event-lifecycle:00000000-0000-0000-0000-000000000111"
    )
    assert build_event_replay_workflow_id(event_id, operation_id) == (
        "event-replay:00000000-0000-0000-0000-000000000111:00000000-0000-0000-0000-000000000222"
    )
    assert build_event_experiment_workflow_id(event_id, operation_id) == (
        "experiment-run:00000000-0000-0000-0000-000000000111:00000000-0000-0000-0000-000000000222"
    )


def test_workflow_contracts_validate_required_fields() -> None:
    from pydantic import ValidationError

    from app.workflows.contracts import (
        EventExperimentInput,
        EventExperimentResult,
        EventIntakeInput,
        EventReplayResult,
        LifecycleSignalCommand,
        LifecycleStatusSnapshot,
    )

    intake = EventIntakeInput(
        operation_id="op-1",
        event_id="evt-1",
        workspace_id="ws-1",
        triggered_by="tester",
    )
    replay = EventReplayResult(
        operation_id="op-2",
        event_id="evt-1",
        workflow_id="event-replay:evt-1:op-2",
        status="succeeded",
        event_version_id="ver-2",
    )
    experiment = EventExperimentInput(
        operation_id="op-exp",
        event_id="evt-1",
        workspace_id="ws-1",
        base_version_id="ver-1",
        parent_branch_id="br-1",
        name="What-if",
        branch_probability=0.4,
        experiment_payload={"name": "What-if"},
        triggered_by="tester",
    )
    experiment_result = EventExperimentResult(
        operation_id="op-exp",
        event_id="evt-1",
        workflow_id="experiment-run:evt-1:op-exp",
        status="succeeded",
        branch_id="br-exp",
    )
    snapshot = LifecycleStatusSnapshot(
        event_id="evt-1",
        workflow_id="event-lifecycle:evt-1",
        status="running",
        active_signals=["freeze_event"],
    )
    command = LifecycleSignalCommand(
        action="freeze_event",
        operation_id="op-3",
        reason="risk controls",
        triggered_by="worker",
    )

    assert intake.triggered_by == "tester"
    assert replay.event_version_id == "ver-2"
    assert experiment.branch_probability == 0.4
    assert experiment_result.branch_id == "br-exp"
    assert snapshot.active_signals == ["freeze_event"]
    assert command.operation_id == "op-3"
    assert command.evidence_ids == []
    assert command.trigger_replay is False

    with pytest.raises(ValidationError):
        EventIntakeInput.model_validate(
            {
                "operation_id": "op-1",
                "event_id": "evt-1",
                "workspace_id": "ws-1",
            }
        )

    with pytest.raises(ValidationError):
        LifecycleSignalCommand.model_validate(
            {
                "action": "freeze_event",
                "triggered_by": "worker",
            }
        )


def test_lifecycle_signal_command_defaults_do_not_share_evidence_lists() -> None:
    from app.workflows.contracts import LifecycleSignalCommand

    first = LifecycleSignalCommand(action="add_evidence", operation_id="op-1", triggered_by="worker")
    second = LifecycleSignalCommand(action="add_evidence", operation_id="op-2", triggered_by="worker")

    first.evidence_ids.append("ev-1")

    assert first.evidence_ids == ["ev-1"]
    assert second.evidence_ids == []


@pytest.mark.asyncio
async def test_event_replay_workflow_normalizes_and_resets_correlation_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.observability import get_correlation_id
    from app.workflows.event_replay import EventReplayWorkflow

    seen_correlation_ids: list[str | None] = []

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        seen_correlation_ids.append(get_correlation_id())
        if activity.__name__ == "create_replay_event_version":
            return SimpleNamespace(
                event_id="00000000-0000-0000-0000-000000000111",
                event_version_id="00000000-0000-0000-0000-000000000555",
                version_no=2,
            )
        return {"ok": True}

    monkeypatch.setattr("app.workflows.event_replay.workflow.execute_activity", fake_execute_activity)

    await EventReplayWorkflow().run(
        {
            "operation_id": "00000000-0000-0000-0000-000000000333",
            "event_id": "00000000-0000-0000-0000-000000000111",
            "workspace_id": "00000000-0000-0000-0000-000000000222",
            "reason_code": "new_evidence",
            "triggered_by": "worker",
            "correlation_id": " Trace-Replay-001 ",
        }
    )

    assert seen_correlation_ids != []
    assert set(seen_correlation_ids) == {"trace-replay-001"}
    assert get_correlation_id() is None


@pytest.mark.asyncio
async def test_event_intake_workflow_orchestrates_core_activities(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.workflows.event_intake import EventIntakeWorkflow

    calls: list[tuple[str, dict[str, object]]] = []

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "create_initial_event_version":
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "version_no": 1,
            }
        if activity.__name__ == "create_primary_scenario_branch":
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "branch_id": "00000000-0000-0000-0000-000000000666",
                "branch_kind": "base",
            }
        if activity.__name__ == "emit_branch_updated":
            return {"ok": True}
        if activity.__name__ == "persist_baseline_snapshot":
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "macro_regime": "unknown",
                "pricing_state_hint": "unknown",
            }
        return {"ok": True}

    monkeypatch.setattr("app.workflows.event_intake.workflow.execute_activity", fake_execute_activity)

    result = await EventIntakeWorkflow().run(
        {
            "operation_id": "op-1",
            "event_id": "00000000-0000-0000-0000-000000000111",
            "workspace_id": "00000000-0000-0000-0000-000000000222",
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "succeeded"
    assert result["event_version_id"] == "00000000-0000-0000-0000-000000000555"
    assert calls == [
        (
            "mark_operation_running",
            {
                "operation_id": "op-1",
                "status": "running",
                "stage": "intake_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-1",
                "status": "running",
                "stage": "intake_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "create_initial_event_version",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "based_on_version_id": None,
                "summary": "Initial intake version",
                "change_summary": "Event created and initial version generated",
                "triggered_by": "worker",
            },
        ),
        (
            "create_primary_scenario_branch",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "branch_kind": "base",
                "name": "Base scenario",
                "description": "Initial primary scenario",
            },
        ),
        (
            "persist_baseline_snapshot",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "macro_regime": "unknown",
                "pricing_state_hint": "unknown",
                "notes": "Initial baseline seeded by workflow-worker",
            },
        ),
        (
            "emit_branch_updated",
            {
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "event_id": "00000000-0000-0000-0000-000000000111",
                "branch_id": "00000000-0000-0000-0000-000000000666",
                "branch_kind": "base",
                "triggered_by": "worker",
            },
        ),
        (
            "emit_event_version_created",
            {
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "version_no": 1,
                "triggered_by": "worker",
            },
        ),
        (
            "refresh_dashboard_projection",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
            },
        ),
        (
            "refresh_workbench_projection",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
            },
        ),
        (
            "mark_operation_succeeded",
            {
                "operation_id": "op-1",
                "status": "succeeded",
                "stage": "completed",
                "progress": 100,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-1",
                "status": "succeeded",
                "triggered_by": "worker",
            },
        ),
    ]


@pytest.mark.asyncio
async def test_event_replay_workflow_marks_operation_failed_when_activity_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.workflows.event_replay import EventReplayWorkflow

    calls: list[tuple[str, dict[str, object]]] = []

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "emit_operation_progress":
            return {"ok": True}
        if activity.__name__ == "create_replay_event_version":
            return SimpleNamespace(
                event_id="00000000-0000-0000-0000-000000000111",
                event_version_id="00000000-0000-0000-0000-000000000555",
                version_no=2,
            )
        if activity.__name__ == "persist_baseline_snapshot":
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "macro_regime": "unknown",
                "pricing_state_hint": "unknown",
            }
        if activity.__name__ == "emit_event_version_created":
            return {"ok": True}
        if activity.__name__ == "refresh_dashboard_projection":
            raise RuntimeError("projection refresh failed")
        return {"ok": True}

    monkeypatch.setattr("app.workflows.event_replay.workflow.execute_activity", fake_execute_activity)

    with pytest.raises(RuntimeError, match="projection refresh failed"):
        await EventReplayWorkflow().run(
            {
                "operation_id": "00000000-0000-0000-0000-000000000333",
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "reason_code": "new_evidence",
                "triggered_by": "worker",
            }
        )

    assert calls == [
        (
            "mark_operation_running",
            {
                "operation_id": "00000000-0000-0000-0000-000000000333",
                "status": "running",
                "stage": "replay_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "00000000-0000-0000-0000-000000000333",
                "status": "running",
                "stage": "replay_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "create_replay_event_version",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "based_on_version_id": None,
                "summary": "Replay version",
                "change_summary": "Replay requested due to new_evidence",
                "triggered_by": "worker",
            },
        ),
        (
            "persist_baseline_snapshot",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "macro_regime": "unknown",
                "pricing_state_hint": "unknown",
                "notes": "Replay baseline seeded by workflow-worker",
            },
        ),
        (
            "emit_event_version_created",
            {
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "version_no": 2,
                "triggered_by": "worker",
            },
        ),
        (
            "refresh_dashboard_projection",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
            },
        ),
        (
            "mark_operation_failed",
            {
                "operation_id": "00000000-0000-0000-0000-000000000333",
                "status": "failed",
                "stage": "replay_failed",
                "progress": 100,
                "triggered_by": "worker",
                "error_code": "workflow_activity_error",
                "error_message": "projection refresh failed",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "00000000-0000-0000-0000-000000000333",
                "status": "failed",
                "triggered_by": "worker",
                "error_code": "workflow_activity_error",
            },
        ),
    ]


@pytest.mark.asyncio
async def test_event_lifecycle_workflow_processes_freeze_and_resume_commands(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.workflows.event_lifecycle import EventLifecycleWorkflow

    calls: list[tuple[str, dict[str, object]]] = []
    transitions = iter(
        [
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "from_status": "active",
                "to_status": "frozen",
                "changed": True,
            },
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "from_status": "frozen",
                "to_status": "active",
                "changed": True,
            },
        ]
    )

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "persist_event_state_change":
            return next(transitions)
        return {"ok": True}

    workflow_instance = EventLifecycleWorkflow()

    async def fake_wait_condition(predicate):
        if not predicate():
            workflow_instance._terminate_requested = True

    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.execute_activity", fake_execute_activity)
    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.wait_condition", fake_wait_condition)

    workflow_instance.freeze_event(
        {
            "operation_id": "op-freeze",
            "reason": "risk controls",
            "triggered_by": "worker",
        }
    )
    workflow_instance.resume_event(
        {
            "operation_id": "op-resume",
            "reason": "clearance restored",
            "triggered_by": "worker",
        }
    )

    result = await workflow_instance.run(
        {
            "event_id": "00000000-0000-0000-0000-000000000111",
            "workspace_id": "00000000-0000-0000-0000-000000000222",
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "running"
    assert result["active_signals"] == ["freeze_event", "resume_event"]
    assert workflow_instance.get_latest_operation_id() == "op-resume"
    assert calls == [
        (
            "mark_operation_running",
            {
                "operation_id": "op-freeze",
                "status": "running",
                "stage": "freeze_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-freeze",
                "status": "running",
                "stage": "freeze_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "persist_event_state_change",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "to_status": "frozen",
                "reason_code": "manual_freeze",
                "reason_text": "risk controls",
                "triggered_by": "worker",
            },
        ),
        (
            "emit_event_state_changed",
            {
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "event_id": "00000000-0000-0000-0000-000000000111",
                "from_status": "active",
                "to_status": "frozen",
                "triggered_by": "worker",
            },
        ),
        (
            "mark_operation_succeeded",
            {
                "operation_id": "op-freeze",
                "status": "succeeded",
                "stage": "completed",
                "progress": 100,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-freeze",
                "status": "succeeded",
                "triggered_by": "worker",
            },
        ),
        (
            "mark_operation_running",
            {
                "operation_id": "op-resume",
                "status": "running",
                "stage": "resume_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-resume",
                "status": "running",
                "stage": "resume_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "persist_event_state_change",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "to_status": "active",
                "reason_code": "manual_resume",
                "reason_text": "clearance restored",
                "triggered_by": "worker",
            },
        ),
        (
            "emit_event_state_changed",
            {
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "event_id": "00000000-0000-0000-0000-000000000111",
                "from_status": "frozen",
                "to_status": "active",
                "triggered_by": "worker",
            },
        ),
        (
            "mark_operation_succeeded",
            {
                "operation_id": "op-resume",
                "status": "succeeded",
                "stage": "completed",
                "progress": 100,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-resume",
                "status": "succeeded",
                "triggered_by": "worker",
            },
        ),
    ]


@pytest.mark.asyncio
async def test_event_lifecycle_workflow_cancels_inflight_freeze_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.workflows.event_lifecycle import EventLifecycleWorkflow

    calls: list[tuple[str, dict[str, object]]] = []
    workflow_instance = EventLifecycleWorkflow()

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "emit_operation_progress":
            workflow_instance.cancel_requested(
                {
                    "operation_id": "op-freeze",
                    "triggered_by": "worker",
                }
            )
            return {"ok": True}
        if activity.__name__ == "persist_event_state_change":
            raise AssertionError("cancelled freeze command should not mutate event state")
        return {"ok": True}

    async def fake_wait_condition(predicate):
        if not predicate():
            workflow_instance._terminate_requested = True

    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.execute_activity", fake_execute_activity)
    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.wait_condition", fake_wait_condition)

    workflow_instance.freeze_event(
        {
            "operation_id": "op-freeze",
            "reason": "risk controls",
            "triggered_by": "worker",
        }
    )

    result = await workflow_instance.run(
        {
            "event_id": "00000000-0000-0000-0000-000000000111",
            "workspace_id": "00000000-0000-0000-0000-000000000222",
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "running"
    assert result["active_signals"] == ["freeze_event", "cancel_requested"]
    assert workflow_instance.get_latest_operation_id() == "op-freeze"
    assert calls == [
        (
            "mark_operation_running",
            {
                "operation_id": "op-freeze",
                "status": "running",
                "stage": "freeze_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-freeze",
                "status": "running",
                "stage": "freeze_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "mark_operation_cancelled",
            {
                "operation_id": "op-freeze",
                "status": "cancelled",
                "stage": "cancelled",
                "progress": 100,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-freeze",
                "status": "cancelled",
                "triggered_by": "worker",
            },
        ),
    ]


@pytest.mark.asyncio
async def test_event_lifecycle_workflow_processes_add_evidence_without_replay(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.workflows.event_lifecycle import EventLifecycleWorkflow

    calls: list[tuple[str, dict[str, object]]] = []

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "handle_evidence_signal":
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "evidence_count": 2,
                "triggered_by": "worker",
            }
        return {"ok": True}

    workflow_instance = EventLifecycleWorkflow()

    async def fake_wait_condition(predicate):
        if not predicate():
            workflow_instance._terminate_requested = True

    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.execute_activity", fake_execute_activity)
    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.wait_condition", fake_wait_condition)

    workflow_instance.add_evidence(
        {
            "operation_id": "op-evidence",
            "evidence_ids": ["ev-1", "ev-2"],
            "trigger_replay": False,
            "triggered_by": "worker",
        }
    )

    result = await workflow_instance.run(
        {
            "event_id": "00000000-0000-0000-0000-000000000111",
            "workspace_id": "00000000-0000-0000-0000-000000000222",
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "running"
    assert result["active_signals"] == ["add_evidence"]
    assert workflow_instance.get_latest_operation_id() == "op-evidence"
    assert calls == [
        (
            "mark_operation_running",
            {
                "operation_id": "op-evidence",
                "status": "running",
                "stage": "evidence_attach_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-evidence",
                "status": "running",
                "stage": "evidence_attach_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "handle_evidence_signal",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "evidence_ids": ["ev-1", "ev-2"],
                "triggered_by": "worker",
            },
        ),
        (
            "mark_operation_succeeded",
            {
                "operation_id": "op-evidence",
                "status": "succeeded",
                "stage": "completed",
                "progress": 100,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-evidence",
                "status": "succeeded",
                "triggered_by": "worker",
            },
        ),
    ]


@pytest.mark.asyncio
async def test_event_lifecycle_workflow_processes_evidence_attach_then_replay(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.workflows.event_lifecycle import EventLifecycleWorkflow

    calls: list[tuple[str, dict[str, object]]] = []

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "handle_evidence_signal":
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "evidence_count": 1,
                "triggered_by": "worker",
            }
        if activity.__name__ == "create_replay_event_version":
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "version_no": 2,
            }
        if activity.__name__ == "persist_baseline_snapshot":
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "macro_regime": "unknown",
                "pricing_state_hint": "unknown",
            }
        return {"ok": True}

    workflow_instance = EventLifecycleWorkflow()

    async def fake_wait_condition(predicate):
        if not predicate():
            workflow_instance._terminate_requested = True

    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.execute_activity", fake_execute_activity)
    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.wait_condition", fake_wait_condition)

    workflow_instance.add_evidence(
        {
            "operation_id": "op-evidence",
            "evidence_ids": ["ev-1"],
            "trigger_replay": True,
            "triggered_by": "worker",
        }
    )
    workflow_instance.request_replay(
        {
            "operation_id": "op-evidence",
            "reason_code": "evidence_attached",
            "triggered_by": "worker",
        }
    )

    result = await workflow_instance.run(
        {
            "event_id": "00000000-0000-0000-0000-000000000111",
            "workspace_id": "00000000-0000-0000-0000-000000000222",
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "running"
    assert result["active_signals"] == ["add_evidence", "request_replay"]
    assert workflow_instance.get_latest_operation_id() == "op-evidence"
    assert workflow_instance.get_latest_version_id() == "00000000-0000-0000-0000-000000000555"
    assert calls == [
        (
            "mark_operation_running",
            {
                "operation_id": "op-evidence",
                "status": "running",
                "stage": "evidence_attach_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-evidence",
                "status": "running",
                "stage": "evidence_attach_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "handle_evidence_signal",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "evidence_ids": ["ev-1"],
                "triggered_by": "worker",
            },
        ),
        (
            "mark_operation_running",
            {
                "operation_id": "op-evidence",
                "status": "running",
                "stage": "replay_started",
                "progress": 40,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-evidence",
                "status": "running",
                "stage": "replay_started",
                "progress": 40,
                "triggered_by": "worker",
            },
        ),
        (
            "create_replay_event_version",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "based_on_version_id": None,
                "summary": "Replay version",
                "change_summary": "Replay requested due to evidence_attached",
                "triggered_by": "worker",
            },
        ),
        (
            "persist_baseline_snapshot",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "macro_regime": "unknown",
                "pricing_state_hint": "unknown",
                "notes": "Replay baseline seeded by workflow-worker",
            },
        ),
        (
            "emit_event_version_created",
            {
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "version_no": 2,
                "triggered_by": "worker",
            },
        ),
        (
            "refresh_dashboard_projection",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
            },
        ),
        (
            "refresh_workbench_projection",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
            },
        ),
        (
            "mark_operation_succeeded",
            {
                "operation_id": "op-evidence",
                "status": "succeeded",
                "stage": "completed",
                "progress": 100,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-evidence",
                "status": "succeeded",
                "triggered_by": "worker",
            },
        ),
    ]


@pytest.mark.asyncio
async def test_event_lifecycle_workflow_cancels_inflight_evidence_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.workflows.event_lifecycle import EventLifecycleWorkflow

    calls: list[tuple[str, dict[str, object]]] = []
    workflow_instance = EventLifecycleWorkflow()

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "handle_evidence_signal":
            workflow_instance.cancel_requested(
                {
                    "operation_id": "op-evidence",
                    "triggered_by": "worker",
                }
            )
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "evidence_count": 2,
                "triggered_by": "worker",
            }
        if activity.__name__ == "mark_operation_succeeded":
            raise AssertionError("cancelled evidence command should not be marked succeeded")
        return {"ok": True}

    async def fake_wait_condition(predicate):
        if not predicate():
            workflow_instance._terminate_requested = True

    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.execute_activity", fake_execute_activity)
    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.wait_condition", fake_wait_condition)

    workflow_instance.add_evidence(
        {
            "operation_id": "op-evidence",
            "evidence_ids": ["ev-1", "ev-2"],
            "trigger_replay": False,
            "triggered_by": "worker",
        }
    )

    result = await workflow_instance.run(
        {
            "event_id": "00000000-0000-0000-0000-000000000111",
            "workspace_id": "00000000-0000-0000-0000-000000000222",
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "running"
    assert result["active_signals"] == ["add_evidence", "cancel_requested"]
    assert workflow_instance.get_latest_operation_id() == "op-evidence"
    assert calls == [
        (
            "mark_operation_running",
            {
                "operation_id": "op-evidence",
                "status": "running",
                "stage": "evidence_attach_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-evidence",
                "status": "running",
                "stage": "evidence_attach_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "handle_evidence_signal",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "evidence_ids": ["ev-1", "ev-2"],
                "triggered_by": "worker",
            },
        ),
        (
            "mark_operation_cancelled",
            {
                "operation_id": "op-evidence",
                "status": "cancelled",
                "stage": "cancelled",
                "progress": 100,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-evidence",
                "status": "cancelled",
                "triggered_by": "worker",
            },
        ),
    ]


@pytest.mark.asyncio
async def test_event_lifecycle_workflow_cancels_inflight_replay_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.workflows.event_lifecycle import EventLifecycleWorkflow

    calls: list[tuple[str, dict[str, object]]] = []
    workflow_instance = EventLifecycleWorkflow()

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "create_replay_event_version":
            workflow_instance.cancel_requested(
                {
                    "operation_id": "op-replay",
                    "triggered_by": "worker",
                }
            )
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "event_version_id": "00000000-0000-0000-0000-000000000555",
                "version_no": 2,
            }
        if activity.__name__ == "persist_baseline_snapshot":
            raise AssertionError("cancelled replay command should not continue after version creation")
        if activity.__name__ == "mark_operation_succeeded":
            raise AssertionError("cancelled replay command should not be marked succeeded")
        return {"ok": True}

    async def fake_wait_condition(predicate):
        if not predicate():
            workflow_instance._terminate_requested = True

    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.execute_activity", fake_execute_activity)
    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.wait_condition", fake_wait_condition)

    workflow_instance.request_replay(
        {
            "operation_id": "op-replay",
            "reason_code": "manual_cancel_test",
            "triggered_by": "worker",
        }
    )

    result = await workflow_instance.run(
        {
            "event_id": "00000000-0000-0000-0000-000000000111",
            "workspace_id": "00000000-0000-0000-0000-000000000222",
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "running"
    assert result["active_signals"] == ["request_replay", "cancel_requested"]
    assert workflow_instance.get_latest_operation_id() == "op-replay"
    assert workflow_instance.get_latest_version_id() == "00000000-0000-0000-0000-000000000555"
    assert calls == [
        (
            "mark_operation_running",
            {
                "operation_id": "op-replay",
                "status": "running",
                "stage": "replay_started",
                "progress": 40,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-replay",
                "status": "running",
                "stage": "replay_started",
                "progress": 40,
                "triggered_by": "worker",
            },
        ),
        (
            "create_replay_event_version",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "based_on_version_id": None,
                "summary": "Replay version",
                "change_summary": "Replay requested due to manual_cancel_test",
                "triggered_by": "worker",
            },
        ),
        (
            "mark_operation_cancelled",
            {
                "operation_id": "op-replay",
                "status": "cancelled",
                "stage": "cancelled",
                "progress": 100,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-replay",
                "status": "cancelled",
                "triggered_by": "worker",
            },
        ),
    ]


@pytest.mark.asyncio
async def test_event_lifecycle_workflow_skips_cancelled_pending_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.workflows.event_lifecycle import EventLifecycleWorkflow

    calls: list[tuple[str, dict[str, object]]] = []

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "persist_event_state_change":
            raise AssertionError("cancelled command should not mutate event state")
        return {"ok": True}

    workflow_instance = EventLifecycleWorkflow()

    async def fake_wait_condition(predicate):
        if not predicate():
            workflow_instance._terminate_requested = True

    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.execute_activity", fake_execute_activity)
    monkeypatch.setattr("app.workflows.event_lifecycle.workflow.wait_condition", fake_wait_condition)

    workflow_instance.freeze_event(
        {
            "operation_id": "op-freeze",
            "reason": "risk controls",
            "triggered_by": "worker",
        }
    )
    workflow_instance.cancel_requested(
        {
            "operation_id": "op-freeze",
            "triggered_by": "worker",
        }
    )

    result = await workflow_instance.run(
        {
            "event_id": "00000000-0000-0000-0000-000000000111",
            "workspace_id": "00000000-0000-0000-0000-000000000222",
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "running"
    assert result["active_signals"] == ["freeze_event", "cancel_requested"]
    assert workflow_instance.get_latest_operation_id() == "op-freeze"
    assert calls == [
        (
            "mark_operation_cancelled",
            {
                "operation_id": "op-freeze",
                "status": "cancelled",
                "stage": "cancelled",
                "progress": 100,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000222",
                "operation_id": "op-freeze",
                "status": "cancelled",
                "triggered_by": "worker",
            },
        ),
    ]


@pytest.mark.asyncio
async def test_event_experiment_workflow_creates_branch_and_completes_operation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.workflows.event_experiment import EventExperimentWorkflow

    calls: list[tuple[str, dict[str, object]]] = []

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "create_experiment_branch":
            return {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "branch_id": "00000000-0000-0000-0000-000000000555",
                "branch_kind": "secondary_shock",
            }
        return {"ok": True}

    monkeypatch.setattr("app.workflows.event_experiment.workflow.execute_activity", fake_execute_activity)

    result = await EventExperimentWorkflow().run(
        {
            "operation_id": "00000000-0000-0000-0000-000000000222",
            "event_id": "00000000-0000-0000-0000-000000000111",
            "workspace_id": "00000000-0000-0000-0000-000000000333",
            "base_version_id": "00000000-0000-0000-0000-000000000444",
            "parent_branch_id": "00000000-0000-0000-0000-000000000666",
            "name": "Dollar squeeze what-if",
            "branch_probability": 0.35,
            "experiment_payload": {"name": "Dollar squeeze what-if"},
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "succeeded"
    assert result["branch_id"] == "00000000-0000-0000-0000-000000000555"
    assert calls == [
        (
            "mark_operation_running",
            {
                "operation_id": "00000000-0000-0000-0000-000000000222",
                "status": "running",
                "stage": "experiment_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000333",
                "operation_id": "00000000-0000-0000-0000-000000000222",
                "status": "running",
                "stage": "experiment_started",
                "progress": 10,
                "triggered_by": "worker",
            },
        ),
        (
            "create_experiment_branch",
            {
                "operation_id": "00000000-0000-0000-0000-000000000222",
                "event_id": "00000000-0000-0000-0000-000000000111",
                "parent_branch_id": "00000000-0000-0000-0000-000000000666",
                "base_version_id": "00000000-0000-0000-0000-000000000444",
                "name": "Dollar squeeze what-if",
                "branch_probability": 0.35,
                "experiment_payload": {"name": "Dollar squeeze what-if"},
                "triggered_by": "worker",
            },
        ),
        (
            "emit_branch_updated",
            {
                "workspace_id": "00000000-0000-0000-0000-000000000333",
                "event_id": "00000000-0000-0000-0000-000000000111",
                "branch_id": "00000000-0000-0000-0000-000000000555",
                "branch_kind": "secondary_shock",
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_progress",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000333",
                "operation_id": "00000000-0000-0000-0000-000000000222",
                "status": "running",
                "stage": "experiment_outputs_materialized",
                "progress": 80,
                "triggered_by": "worker",
            },
        ),
        (
            "materialize_experiment_compare_pack",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "branch_id": "00000000-0000-0000-0000-000000000555",
                "base_version_id": "00000000-0000-0000-0000-000000000444",
                "experiment_payload": {"name": "Dollar squeeze what-if"},
                "triggered_by": "worker",
            },
        ),
        (
            "mark_operation_succeeded",
            {
                "operation_id": "00000000-0000-0000-0000-000000000222",
                "status": "succeeded",
                "stage": "completed",
                "progress": 100,
                "triggered_by": "worker",
            },
        ),
        (
            "emit_operation_completed",
            {
                "event_id": "00000000-0000-0000-0000-000000000111",
                "workspace_id": "00000000-0000-0000-0000-000000000333",
                "operation_id": "00000000-0000-0000-0000-000000000222",
                "status": "succeeded",
                "triggered_by": "worker",
            },
        ),
    ]
