from __future__ import annotations

from datetime import timedelta
from typing import cast
from uuid import UUID

from temporalio import workflow

from app.observability import reset_correlation_id, resolve_correlation_id, set_correlation_id
from app.activities import (
    create_experiment_branch,
    emit_branch_updated,
    emit_operation_completed,
    emit_operation_progress,
    materialize_experiment_compare_pack,
    mark_operation_failed,
    mark_operation_running,
    mark_operation_succeeded,
)
from app.workflow_ids import build_event_experiment_workflow_id
from app.workflows.contracts import EventExperimentInput, EventExperimentResult

ACTIVITY_TIMEOUT = timedelta(seconds=30)


@workflow.defn(name="experiment-run")
class EventExperimentWorkflow:
    @workflow.run
    async def run(self, payload: dict[str, object]) -> dict[str, str | None]:
        experiment = EventExperimentInput.model_validate(payload)
        correlation_token = set_correlation_id(resolve_correlation_id(experiment.correlation_id))
        branch_id: str | None = None
        try:
            await workflow.execute_activity(
                mark_operation_running,
                {
                    "operation_id": experiment.operation_id,
                    "status": "running",
                    "stage": "experiment_started",
                    "progress": 10,
                    "triggered_by": experiment.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            await workflow.execute_activity(
                emit_operation_progress,
                {
                    "event_id": experiment.event_id,
                    "workspace_id": experiment.workspace_id,
                    "operation_id": experiment.operation_id,
                    "status": "running",
                    "stage": "experiment_started",
                    "progress": 10,
                    "triggered_by": experiment.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            branch_result = await workflow.execute_activity(
                create_experiment_branch,
                {
                    "operation_id": experiment.operation_id,
                    "event_id": experiment.event_id,
                    "parent_branch_id": experiment.parent_branch_id,
                    "base_version_id": experiment.base_version_id,
                    "name": experiment.name,
                    "branch_probability": experiment.branch_probability,
                    "experiment_payload": experiment.experiment_payload,
                    "triggered_by": experiment.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            branch_result_payload = cast(dict[str, object], branch_result)
            branch_id = str(branch_result_payload["branch_id"])
            await workflow.execute_activity(
                emit_branch_updated,
                {
                    "workspace_id": experiment.workspace_id,
                    "event_id": experiment.event_id,
                    "branch_id": branch_id,
                    "branch_kind": str(branch_result_payload["branch_kind"]),
                    "triggered_by": experiment.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            await workflow.execute_activity(
                emit_operation_progress,
                {
                    "event_id": experiment.event_id,
                    "workspace_id": experiment.workspace_id,
                    "operation_id": experiment.operation_id,
                    "status": "running",
                    "stage": "experiment_outputs_materialized",
                    "progress": 80,
                    "triggered_by": experiment.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            await workflow.execute_activity(
                materialize_experiment_compare_pack,
                {
                    "event_id": experiment.event_id,
                    "branch_id": branch_id,
                    "base_version_id": experiment.base_version_id,
                    "experiment_payload": experiment.experiment_payload,
                    "triggered_by": experiment.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
        except Exception as exc:
            await workflow.execute_activity(
                mark_operation_failed,
                {
                    "operation_id": experiment.operation_id,
                    "status": "failed",
                    "stage": "experiment_failed",
                    "progress": 100,
                    "triggered_by": experiment.triggered_by,
                    "error_code": "workflow_activity_error",
                    "error_message": str(exc),
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            await workflow.execute_activity(
                emit_operation_completed,
                {
                    "event_id": experiment.event_id,
                    "workspace_id": experiment.workspace_id,
                    "operation_id": experiment.operation_id,
                    "status": "failed",
                    "triggered_by": experiment.triggered_by,
                    "error_code": "workflow_activity_error",
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            raise

        await workflow.execute_activity(
            mark_operation_succeeded,
            {
                "operation_id": experiment.operation_id,
                "status": "succeeded",
                "stage": "completed",
                "progress": 100,
                "triggered_by": experiment.triggered_by,
            },
            start_to_close_timeout=ACTIVITY_TIMEOUT,
        )
        await workflow.execute_activity(
            emit_operation_completed,
            {
                "event_id": experiment.event_id,
                "workspace_id": experiment.workspace_id,
                "operation_id": experiment.operation_id,
                "status": "succeeded",
                "triggered_by": experiment.triggered_by,
            },
            start_to_close_timeout=ACTIVITY_TIMEOUT,
        )
        result = EventExperimentResult(
            operation_id=experiment.operation_id,
            event_id=experiment.event_id,
            workflow_id=build_event_experiment_workflow_id(UUID(experiment.event_id), UUID(experiment.operation_id)),
            status="succeeded",
            branch_id=branch_id,
        )
        try:
            return result.model_dump()
        finally:
            reset_correlation_id(correlation_token)
