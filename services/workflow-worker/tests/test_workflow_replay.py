from __future__ import annotations

import pytest

EVENT_ID = "00000000-0000-0000-0000-000000000111"
OPERATION_ID = "00000000-0000-0000-0000-000000000222"
WORKSPACE_ID = "00000000-0000-0000-0000-000000000333"


@pytest.mark.asyncio
async def test_event_intake_workflow_replay_safe_activity_sequence(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.workflows.event_intake import EventIntakeWorkflow

    calls: list[str] = []

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append(activity.__name__)
        if activity.__name__ == "create_initial_event_version":
            return {
                "event_id": EVENT_ID,
                "event_version_id": "00000000-0000-0000-0000-000000000444",
                "version_no": 1,
            }
        if activity.__name__ == "create_primary_scenario_branch":
            return {
                "event_id": EVENT_ID,
                "branch_id": "00000000-0000-0000-0000-000000000555",
                "branch_kind": "base",
            }
        if activity.__name__ == "persist_baseline_snapshot":
            return {
                "event_id": EVENT_ID,
                "event_version_id": "00000000-0000-0000-0000-000000000444",
                "macro_regime": "unknown",
                "pricing_state_hint": "unknown",
            }
        return {"ok": True}

    monkeypatch.setattr("app.workflows.event_intake.workflow.execute_activity", fake_execute_activity)

    result = await EventIntakeWorkflow().run(
        {
            "operation_id": OPERATION_ID,
            "event_id": EVENT_ID,
            "workspace_id": WORKSPACE_ID,
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "succeeded"
    assert result["event_version_id"] == "00000000-0000-0000-0000-000000000444"
    assert calls == [
        "mark_operation_running",
        "emit_operation_progress",
            "create_initial_event_version",
        "create_primary_scenario_branch",
        "persist_baseline_snapshot",
        "emit_branch_updated",
        "emit_event_version_created",
        "refresh_dashboard_projection",
            "refresh_workbench_projection",
            "mark_operation_succeeded",
            "emit_operation_completed",
        ]


@pytest.mark.asyncio
async def test_event_replay_workflow_replay_safe_activity_sequence(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.workflows.event_replay import EventReplayWorkflow

    calls: list[str] = []

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append(activity.__name__)
        if activity.__name__ == "create_replay_event_version":
            return {
                "event_id": EVENT_ID,
                "event_version_id": "00000000-0000-0000-0000-000000000666",
                "version_no": 2,
            }
        if activity.__name__ == "persist_baseline_snapshot":
            return {
                "event_id": EVENT_ID,
                "event_version_id": "00000000-0000-0000-0000-000000000666",
                "macro_regime": "policy_pause",
                "pricing_state_hint": "partially_priced",
            }
        return {"ok": True}

    monkeypatch.setattr("app.workflows.event_replay.workflow.execute_activity", fake_execute_activity)

    result = await EventReplayWorkflow().run(
        {
            "operation_id": OPERATION_ID,
            "event_id": EVENT_ID,
            "workspace_id": WORKSPACE_ID,
            "reason_code": "new_evidence",
            "triggered_by": "worker",
        }
    )

    assert result["status"] == "succeeded"
    assert result["event_version_id"] == "00000000-0000-0000-0000-000000000666"
    assert calls == [
        "mark_operation_running",
        "emit_operation_progress",
        "create_replay_event_version",
        "persist_baseline_snapshot",
        "emit_event_version_created",
        "refresh_dashboard_projection",
        "refresh_workbench_projection",
        "mark_operation_succeeded",
        "emit_operation_completed",
    ]


@pytest.mark.asyncio
async def test_event_replay_workflow_marks_failed_and_emits_failed_completion(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.workflows.event_replay import EventReplayWorkflow

    calls: list[tuple[str, dict[str, object]]] = []

    async def fake_execute_activity(activity, arg, **kwargs):
        del kwargs
        calls.append((activity.__name__, arg))
        if activity.__name__ == "create_replay_event_version":
            raise RuntimeError("projection pipeline unavailable")
        return {"ok": True}

    monkeypatch.setattr("app.workflows.event_replay.workflow.execute_activity", fake_execute_activity)

    with pytest.raises(RuntimeError, match="projection pipeline unavailable"):
        await EventReplayWorkflow().run(
            {
                "operation_id": OPERATION_ID,
                "event_id": EVENT_ID,
                "workspace_id": WORKSPACE_ID,
                "reason_code": "new_evidence",
                "triggered_by": "worker",
            }
        )

    assert [name for name, _ in calls] == [
        "mark_operation_running",
        "emit_operation_progress",
        "create_replay_event_version",
        "mark_operation_failed",
        "emit_operation_completed",
    ]
    failed_update = calls[3][1]
    failed_completion = calls[4][1]
    assert failed_update["status"] == "failed"
    assert failed_update["stage"] == "replay_failed"
    assert failed_update["error_code"] == "workflow_activity_error"
    assert failed_completion["status"] == "failed"
    assert failed_completion["error_code"] == "workflow_activity_error"
