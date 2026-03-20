from __future__ import annotations

import asyncio
import logging

from temporalio.client import Client
from temporalio.worker import Worker

from app.activities import (
    persist_baseline_snapshot,
    create_primary_scenario_branch,
    create_experiment_branch,
    persist_event_state_change,
    create_initial_event_version,
    create_replay_event_version,
    emit_branch_updated,
    emit_event_state_changed,
    emit_event_version_created,
    emit_operation_completed,
    emit_operation_progress,
    handle_evidence_signal,
    mark_operation_cancelled,
    mark_operation_failed,
    mark_operation_running,
    mark_operation_succeeded,
    refresh_dashboard_projection,
    refresh_workbench_projection,
)
from app.config import WorkerSettings, get_settings
from app.infrastructure.db.session import configure_session_factory, create_session_factory
from app.observability.tracing import begin_worker_trace, reset_worker_trace
from app.workflows import EventExperimentWorkflow, EventIntakeWorkflow, EventLifecycleWorkflow, EventReplayWorkflow


async def create_temporal_client(settings: WorkerSettings) -> Client:
    return await Client.connect(
        settings.temporal_host,
        namespace=settings.temporal_namespace,
    )


def get_registered_workflows() -> list[type]:
    return [
        EventIntakeWorkflow,
        EventReplayWorkflow,
        EventLifecycleWorkflow,
        EventExperimentWorkflow,
    ]


def get_registered_activities() -> list[object]:
    return [
        persist_baseline_snapshot,
        create_primary_scenario_branch,
        create_experiment_branch,
        persist_event_state_change,
        mark_operation_running,
        mark_operation_succeeded,
        mark_operation_failed,
        mark_operation_cancelled,
        create_initial_event_version,
        create_replay_event_version,
        emit_branch_updated,
        emit_event_version_created,
        emit_event_state_changed,
        emit_operation_progress,
        emit_operation_completed,
        refresh_dashboard_projection,
        refresh_workbench_projection,
        handle_evidence_signal,
    ]


async def run_worker(settings: WorkerSettings | None = None) -> None:
    resolved_settings = settings or get_settings()
    trace_context, trace_token = begin_worker_trace(resolved_settings)
    configure_session_factory(create_session_factory(resolved_settings))
    try:
        client = await create_temporal_client(resolved_settings)
        worker = Worker(
            client,
            task_queue=resolved_settings.temporal_task_queue,
            workflows=get_registered_workflows(),
            activities=get_registered_activities(),
        )
        logging.info(
            "Workflow worker starting for host=%s namespace=%s queue=%s trace_id=%s correlation_id=%s",
            resolved_settings.temporal_host,
            resolved_settings.temporal_namespace,
            resolved_settings.temporal_task_queue,
            trace_context.trace_id,
            trace_context.correlation_id,
        )
        await worker.run()
    finally:
        reset_worker_trace(trace_token)


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    await run_worker()


if __name__ == "__main__":
    asyncio.run(main())
