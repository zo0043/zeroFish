from __future__ import annotations

from datetime import timedelta
import importlib
from uuid import UUID

workflow = importlib.import_module("temporalio.workflow")

from app.observability import reset_correlation_id, resolve_correlation_id, set_correlation_id
from app.activities import (
    create_replay_event_version,
    emit_event_version_created,
    emit_operation_completed,
    emit_operation_progress,
    mark_operation_failed,
    mark_operation_running,
    mark_operation_succeeded,
    persist_baseline_snapshot,
    refresh_dashboard_projection,
    refresh_workbench_projection,
)
from app.workflow_ids import build_event_replay_workflow_id
from app.workflows.contracts import EventReplayInput, EventReplayResult

ACTIVITY_TIMEOUT = timedelta(seconds=30)


@workflow.defn(name="event-replay")
class EventReplayWorkflow:
    @workflow.run
    async def run(self, payload: dict[str, str]) -> dict[str, str | None]:
        replay = EventReplayInput.model_validate(payload)
        correlation_token = set_correlation_id(resolve_correlation_id(replay.correlation_id))
        event_version_id: str | None = None
        result_payload: dict[str, str | None] | None = None
        try:
            await workflow.execute_activity(
                mark_operation_running,
                {
                    "operation_id": replay.operation_id,
                    "status": "running",
                    "stage": "replay_started",
                    "progress": 10,
                    "triggered_by": replay.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            try:
                await workflow.execute_activity(
                    emit_operation_progress,
                    {
                        "event_id": replay.event_id,
                        "workspace_id": replay.workspace_id,
                        "operation_id": replay.operation_id,
                        "status": "running",
                        "stage": "replay_started",
                        "progress": 10,
                        "triggered_by": replay.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                version_result = await workflow.execute_activity(
                    create_replay_event_version,
                    {
                        "event_id": replay.event_id,
                        "based_on_version_id": None,
                        "summary": "Replay version",
                        "change_summary": f"Replay requested due to {replay.reason_code}",
                        "triggered_by": replay.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                event_version_id = str(version_result.event_version_id)
                await workflow.execute_activity(
                    persist_baseline_snapshot,
                    {
                        "event_id": replay.event_id,
                        "event_version_id": event_version_id,
                        "macro_regime": "unknown",
                        "pricing_state_hint": "unknown",
                        "notes": "Replay baseline seeded by workflow-worker",
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    emit_event_version_created,
                    {
                        "workspace_id": replay.workspace_id,
                        "event_id": replay.event_id,
                        "event_version_id": event_version_id,
                        "version_no": version_result.version_no,
                        "triggered_by": replay.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    refresh_dashboard_projection,
                    {
                        "event_id": replay.event_id,
                        "event_version_id": event_version_id,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    refresh_workbench_projection,
                    {
                        "event_id": replay.event_id,
                        "event_version_id": event_version_id,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
            except Exception as exc:
                await workflow.execute_activity(
                    mark_operation_failed,
                    {
                        "operation_id": replay.operation_id,
                        "status": "failed",
                        "stage": "replay_failed",
                        "progress": 100,
                        "triggered_by": replay.triggered_by,
                        "error_code": "workflow_activity_error",
                        "error_message": str(exc),
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    emit_operation_completed,
                    {
                        "event_id": replay.event_id,
                        "workspace_id": replay.workspace_id,
                        "operation_id": replay.operation_id,
                        "status": "failed",
                        "triggered_by": replay.triggered_by,
                        "error_code": "workflow_activity_error",
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                raise
            await workflow.execute_activity(
                mark_operation_succeeded,
                {
                    "operation_id": replay.operation_id,
                    "status": "succeeded",
                    "stage": "completed",
                    "progress": 100,
                    "triggered_by": replay.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            await workflow.execute_activity(
                emit_operation_completed,
                {
                    "event_id": replay.event_id,
                    "workspace_id": replay.workspace_id,
                    "operation_id": replay.operation_id,
                    "status": "succeeded",
                    "triggered_by": replay.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            result = EventReplayResult(
                operation_id=replay.operation_id,
                event_id=replay.event_id,
                workflow_id=build_event_replay_workflow_id(UUID(replay.event_id), UUID(replay.operation_id)),
                status="succeeded",
                event_version_id=event_version_id,
            )
            result_payload = result.model_dump()
        finally:
            reset_correlation_id(correlation_token)

        if result_payload is None:
            raise RuntimeError("event replay workflow did not produce a result")
        return result_payload
