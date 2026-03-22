# pyright: reportMissingImports=false
from __future__ import annotations

from datetime import timedelta
from typing import cast
from uuid import UUID

from temporalio import workflow

from app.observability import reset_correlation_id, resolve_correlation_id, set_correlation_id
from app.activities import (
    create_initial_event_version,
    create_primary_scenario_branch,
    emit_branch_updated,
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
from app.workflow_ids import build_event_intake_workflow_id
from app.workflows.contracts import EventIntakeInput, EventIntakeResult

ACTIVITY_TIMEOUT = timedelta(seconds=30)


@workflow.defn(name="event-intake")
class EventIntakeWorkflow:
    @workflow.run
    async def run(self, payload: dict[str, str]) -> dict[str, str | None]:
        intake = EventIntakeInput.model_validate(payload)
        correlation_token = set_correlation_id(resolve_correlation_id(intake.correlation_id))
        event_version_id: str | None = None
        try:
            await workflow.execute_activity(
                mark_operation_running,
                {
                    "operation_id": intake.operation_id,
                    "status": "running",
                    "stage": "intake_started",
                    "progress": 10,
                    "triggered_by": intake.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            try:
                await workflow.execute_activity(
                    emit_operation_progress,
                    {
                        "event_id": intake.event_id,
                        "workspace_id": intake.workspace_id,
                        "operation_id": intake.operation_id,
                        "status": "running",
                        "stage": "intake_started",
                        "progress": 10,
                        "triggered_by": intake.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                version_result = await workflow.execute_activity(
                    create_initial_event_version,
                    {
                        "event_id": intake.event_id,
                        "based_on_version_id": None,
                        "summary": "Initial intake version",
                        "change_summary": "Event created and initial version generated",
                        "triggered_by": intake.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                version_result_payload = cast(dict[str, object], version_result)
                event_version_id = str(version_result_payload["event_version_id"])
                branch_result = await workflow.execute_activity(
                    create_primary_scenario_branch,
                    {
                        "event_id": intake.event_id,
                        "branch_kind": "base",
                        "name": "Base scenario",
                        "description": "Initial primary scenario",
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    persist_baseline_snapshot,
                    {
                        "event_id": intake.event_id,
                        "event_version_id": event_version_id,
                        "macro_regime": "unknown",
                        "pricing_state_hint": "unknown",
                        "notes": "Initial baseline seeded by workflow-worker",
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                branch_result_payload = cast(dict[str, object], branch_result)
                await workflow.execute_activity(
                    emit_branch_updated,
                    {
                        "workspace_id": intake.workspace_id,
                        "event_id": intake.event_id,
                        "branch_id": str(branch_result_payload["branch_id"]),
                        "branch_kind": str(branch_result_payload["branch_kind"]),
                        "triggered_by": intake.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    emit_event_version_created,
                    {
                        "workspace_id": intake.workspace_id,
                        "event_id": intake.event_id,
                        "event_version_id": event_version_id,
                        "version_no": version_result_payload["version_no"],
                        "triggered_by": intake.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    refresh_dashboard_projection,
                    {
                        "event_id": intake.event_id,
                        "event_version_id": event_version_id,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    refresh_workbench_projection,
                    {
                        "event_id": intake.event_id,
                        "event_version_id": event_version_id,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
            except Exception as exc:
                await workflow.execute_activity(
                    mark_operation_failed,
                    {
                        "operation_id": intake.operation_id,
                        "status": "failed",
                        "stage": "intake_failed",
                        "progress": 100,
                        "triggered_by": intake.triggered_by,
                        "error_code": "workflow_activity_error",
                        "error_message": str(exc),
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    emit_operation_completed,
                    {
                        "event_id": intake.event_id,
                        "workspace_id": intake.workspace_id,
                        "operation_id": intake.operation_id,
                        "status": "failed",
                        "triggered_by": intake.triggered_by,
                        "error_code": "workflow_activity_error",
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                raise
            await workflow.execute_activity(
                mark_operation_succeeded,
                {
                    "operation_id": intake.operation_id,
                    "status": "succeeded",
                    "stage": "completed",
                    "progress": 100,
                    "triggered_by": intake.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            await workflow.execute_activity(
                emit_operation_completed,
                {
                    "event_id": intake.event_id,
                    "workspace_id": intake.workspace_id,
                    "operation_id": intake.operation_id,
                    "status": "succeeded",
                    "triggered_by": intake.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            result = EventIntakeResult(
                operation_id=intake.operation_id,
                event_id=intake.event_id,
                workflow_id=build_event_intake_workflow_id(UUID(intake.event_id)),
                status="succeeded",
                event_version_id=event_version_id,
            )
            return result.model_dump()
        finally:
            reset_correlation_id(correlation_token)
