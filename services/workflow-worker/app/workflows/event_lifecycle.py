from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from temporalio import workflow

from app.observability import reset_correlation_id, resolve_correlation_id, set_correlation_id
from app.activities import (
    create_replay_event_version,
    emit_event_state_changed,
    emit_event_version_created,
    emit_operation_completed,
    emit_operation_progress,
    handle_evidence_signal,
    mark_operation_cancelled,
    mark_operation_failed,
    mark_operation_running,
    mark_operation_succeeded,
    persist_event_state_change,
    persist_baseline_snapshot,
    refresh_dashboard_projection,
    refresh_workbench_projection,
)
from app.workflow_ids import build_event_lifecycle_workflow_id
from app.workflows.contracts import EventLifecycleBootstrapInput, LifecycleSignalCommand, LifecycleStatusSnapshot

ACTIVITY_TIMEOUT = timedelta(seconds=30)


@workflow.defn(name="event-lifecycle")
class EventLifecycleWorkflow:
    def __init__(self) -> None:
        self._event_id = ""
        self._workflow_id = ""
        self._workspace_id = ""
        self._status = "bootstrapping"
        self._active_signals: list[str] = []
        self._latest_version_id: str | None = None
        self._latest_operation_id: str | None = None
        self._pending_commands: list[LifecycleSignalCommand] = []
        self._cancelled_operation_ids: set[str] = set()
        self._completed_cancelled_operation_ids: set[str] = set()
        self._terminate_requested = False

    @workflow.run
    async def run(self, payload: dict[str, str]) -> dict[str, object]:
        bootstrap = EventLifecycleBootstrapInput.model_validate(payload)
        correlation_token = set_correlation_id(resolve_correlation_id(bootstrap.correlation_id))
        try:
            self._event_id = bootstrap.event_id
            self._workflow_id = build_event_lifecycle_workflow_id(UUID(bootstrap.event_id))
            self._workspace_id = bootstrap.workspace_id
            self._status = "running"
            while True:
                await workflow.wait_condition(lambda: bool(self._pending_commands) or self._terminate_requested)
                while self._pending_commands:
                    command = self._pending_commands.pop(0)
                    await self._process_lifecycle_command(command)
                if self._terminate_requested:
                    break
            return self.get_current_status()
        finally:
            reset_correlation_id(correlation_token)

    def _build_snapshot(self) -> LifecycleStatusSnapshot:
        return LifecycleStatusSnapshot(
            event_id=self._event_id,
            workflow_id=self._workflow_id,
            status=self._status,
            active_signals=list(self._active_signals),
        )

    def _queue_command(self, signal_name: str, payload: dict[str, object]) -> None:
        command = LifecycleSignalCommand.model_validate({"action": signal_name, **payload})
        self._pending_commands.append(command)
        self._active_signals.append(signal_name)
        self._latest_operation_id = command.operation_id

    async def _process_lifecycle_command(self, command: LifecycleSignalCommand) -> None:
        correlation_token = set_correlation_id(resolve_correlation_id(command.correlation_id))
        try:
            if command.operation_id in self._cancelled_operation_ids:
                await self._process_cancelled_command(command)
                return
            if command.action == "add_evidence":
                await self._process_evidence_command(command)
                return
            if command.action == "request_replay":
                await self._process_replay_command(command)
                return

            target_status = "frozen" if command.action == "freeze_event" else "active"
            reason_code = "manual_freeze" if command.action == "freeze_event" else "manual_resume"
            started_stage = "freeze_started" if command.action == "freeze_event" else "resume_started"
            failed_stage = "freeze_failed" if command.action == "freeze_event" else "resume_failed"
            lifecycle_status = "frozen" if target_status == "frozen" else "running"
            await workflow.execute_activity(
                mark_operation_running,
                {
                    "operation_id": command.operation_id,
                    "status": "running",
                    "stage": started_stage,
                    "progress": 10,
                    "triggered_by": command.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            try:
                await workflow.execute_activity(
                    emit_operation_progress,
                    {
                        "event_id": self._event_id,
                        "workspace_id": self._workspace_id,
                        "operation_id": command.operation_id,
                        "status": "running",
                        "stage": started_stage,
                        "progress": 10,
                        "triggered_by": command.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                if await self._cancel_if_requested(command):
                    return
                result = await workflow.execute_activity(
                    persist_event_state_change,
                    {
                        "event_id": self._event_id,
                        "to_status": target_status,
                        "reason_code": reason_code,
                        "reason_text": command.reason,
                        "triggered_by": command.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                self._status = lifecycle_status
                if result["changed"]:
                    await workflow.execute_activity(
                        emit_event_state_changed,
                        {
                            "workspace_id": self._workspace_id,
                            "event_id": self._event_id,
                            "from_status": result["from_status"],
                            "to_status": result["to_status"],
                            "triggered_by": command.triggered_by,
                        },
                        start_to_close_timeout=ACTIVITY_TIMEOUT,
                    )
                await workflow.execute_activity(
                    mark_operation_succeeded,
                    {
                        "operation_id": command.operation_id,
                        "status": "succeeded",
                        "stage": "completed" if result["changed"] else "noop",
                        "progress": 100,
                        "triggered_by": command.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    emit_operation_completed,
                    {
                        "event_id": self._event_id,
                        "workspace_id": self._workspace_id,
                        "operation_id": command.operation_id,
                        "status": "succeeded",
                        "triggered_by": command.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
            except Exception as exc:
                await workflow.execute_activity(
                    mark_operation_failed,
                    {
                        "operation_id": command.operation_id,
                        "status": "failed",
                        "stage": failed_stage,
                        "progress": 100,
                        "triggered_by": command.triggered_by,
                        "error_code": "workflow_activity_error",
                        "error_message": str(exc),
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    emit_operation_completed,
                    {
                        "event_id": self._event_id,
                        "workspace_id": self._workspace_id,
                        "operation_id": command.operation_id,
                        "status": "failed",
                        "triggered_by": command.triggered_by,
                        "error_code": "workflow_activity_error",
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                raise
        finally:
            reset_correlation_id(correlation_token)

    async def _process_cancelled_command(self, command: LifecycleSignalCommand) -> None:
        if command.operation_id in self._completed_cancelled_operation_ids:
            return
        await workflow.execute_activity(
            mark_operation_cancelled,
            {
                "operation_id": command.operation_id,
                "status": "cancelled",
                "stage": "cancelled",
                "progress": 100,
                "triggered_by": command.triggered_by,
            },
            start_to_close_timeout=ACTIVITY_TIMEOUT,
        )
        await workflow.execute_activity(
            emit_operation_completed,
            {
                "event_id": self._event_id,
                "workspace_id": self._workspace_id,
                "operation_id": command.operation_id,
                "status": "cancelled",
                "triggered_by": command.triggered_by,
            },
            start_to_close_timeout=ACTIVITY_TIMEOUT,
        )
        self._completed_cancelled_operation_ids.add(command.operation_id)

    async def _cancel_if_requested(self, command: LifecycleSignalCommand) -> bool:
        if command.operation_id not in self._cancelled_operation_ids:
            return False
        await self._process_cancelled_command(command)
        return True

    async def _process_evidence_command(self, command: LifecycleSignalCommand) -> None:
        await workflow.execute_activity(
            mark_operation_running,
            {
                "operation_id": command.operation_id,
                "status": "running",
                "stage": "evidence_attach_started",
                "progress": 10,
                "triggered_by": command.triggered_by,
            },
            start_to_close_timeout=ACTIVITY_TIMEOUT,
        )
        try:
            await workflow.execute_activity(
                emit_operation_progress,
                {
                    "event_id": self._event_id,
                    "workspace_id": self._workspace_id,
                    "operation_id": command.operation_id,
                    "status": "running",
                    "stage": "evidence_attach_started",
                    "progress": 10,
                    "triggered_by": command.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            await workflow.execute_activity(
                handle_evidence_signal,
                {
                    "event_id": self._event_id,
                    "evidence_ids": command.evidence_ids,
                    "triggered_by": command.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            if await self._cancel_if_requested(command):
                return
            if not command.trigger_replay:
                await workflow.execute_activity(
                    mark_operation_succeeded,
                    {
                        "operation_id": command.operation_id,
                        "status": "succeeded",
                        "stage": "completed",
                        "progress": 100,
                        "triggered_by": command.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
                await workflow.execute_activity(
                    emit_operation_completed,
                    {
                        "event_id": self._event_id,
                        "workspace_id": self._workspace_id,
                        "operation_id": command.operation_id,
                        "status": "succeeded",
                        "triggered_by": command.triggered_by,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                )
        except Exception as exc:
            await workflow.execute_activity(
                mark_operation_failed,
                {
                    "operation_id": command.operation_id,
                    "status": "failed",
                    "stage": "evidence_attach_failed",
                    "progress": 100,
                    "triggered_by": command.triggered_by,
                    "error_code": "workflow_activity_error",
                    "error_message": str(exc),
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            await workflow.execute_activity(
                emit_operation_completed,
                {
                    "event_id": self._event_id,
                    "workspace_id": self._workspace_id,
                    "operation_id": command.operation_id,
                    "status": "failed",
                    "triggered_by": command.triggered_by,
                    "error_code": "workflow_activity_error",
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            raise

    async def _process_replay_command(self, command: LifecycleSignalCommand) -> None:
        event_version_id: str | None = None
        await workflow.execute_activity(
            mark_operation_running,
            {
                "operation_id": command.operation_id,
                "status": "running",
                "stage": "replay_started",
                "progress": 40,
                "triggered_by": command.triggered_by,
            },
            start_to_close_timeout=ACTIVITY_TIMEOUT,
        )
        try:
            await workflow.execute_activity(
                emit_operation_progress,
                {
                    "event_id": self._event_id,
                    "workspace_id": self._workspace_id,
                    "operation_id": command.operation_id,
                    "status": "running",
                    "stage": "replay_started",
                    "progress": 40,
                    "triggered_by": command.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            version_result = await workflow.execute_activity(
                create_replay_event_version,
                {
                    "event_id": self._event_id,
                    "based_on_version_id": None,
                    "summary": "Replay version",
                    "change_summary": f"Replay requested due to {command.reason_code}",
                    "triggered_by": command.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            event_version_id = version_result["event_version_id"]
            self._latest_version_id = event_version_id
            if await self._cancel_if_requested(command):
                return
            await workflow.execute_activity(
                persist_baseline_snapshot,
                {
                    "event_id": self._event_id,
                    "event_version_id": event_version_id,
                    "macro_regime": "unknown",
                    "pricing_state_hint": "unknown",
                    "notes": "Replay baseline seeded by workflow-worker",
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            if await self._cancel_if_requested(command):
                return
            await workflow.execute_activity(
                emit_event_version_created,
                {
                    "workspace_id": self._workspace_id,
                    "event_id": self._event_id,
                    "event_version_id": event_version_id,
                    "version_no": version_result["version_no"],
                    "triggered_by": command.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            if await self._cancel_if_requested(command):
                return
            await workflow.execute_activity(
                refresh_dashboard_projection,
                {
                    "event_id": self._event_id,
                    "event_version_id": event_version_id,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            if await self._cancel_if_requested(command):
                return
            await workflow.execute_activity(
                refresh_workbench_projection,
                {
                    "event_id": self._event_id,
                    "event_version_id": event_version_id,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            if await self._cancel_if_requested(command):
                return
            await workflow.execute_activity(
                mark_operation_succeeded,
                {
                    "operation_id": command.operation_id,
                    "status": "succeeded",
                    "stage": "completed",
                    "progress": 100,
                    "triggered_by": command.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            await workflow.execute_activity(
                emit_operation_completed,
                {
                    "event_id": self._event_id,
                    "workspace_id": self._workspace_id,
                    "operation_id": command.operation_id,
                    "status": "succeeded",
                    "triggered_by": command.triggered_by,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
        except Exception as exc:
            await workflow.execute_activity(
                mark_operation_failed,
                {
                    "operation_id": command.operation_id,
                    "status": "failed",
                    "stage": "replay_failed",
                    "progress": 100,
                    "triggered_by": command.triggered_by,
                    "error_code": "workflow_activity_error",
                    "error_message": str(exc),
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            await workflow.execute_activity(
                emit_operation_completed,
                {
                    "event_id": self._event_id,
                    "workspace_id": self._workspace_id,
                    "operation_id": command.operation_id,
                    "status": "failed",
                    "triggered_by": command.triggered_by,
                    "error_code": "workflow_activity_error",
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
            )
            raise

    @workflow.signal(name="add_evidence")
    def add_evidence(self, payload: dict[str, object]) -> None:
        self._queue_command("add_evidence", payload)

    @workflow.signal(name="freeze_event")
    def freeze_event(self, payload: dict[str, object]) -> None:
        self._queue_command("freeze_event", payload)

    @workflow.signal(name="resume_event")
    def resume_event(self, payload: dict[str, object]) -> None:
        self._queue_command("resume_event", payload)

    @workflow.signal(name="request_replay")
    def request_replay(self, payload: dict[str, object]) -> None:
        self._queue_command("request_replay", payload)

    @workflow.signal(name="cancel_requested")
    def cancel_requested(self, payload: dict[str, object]) -> None:
        command = LifecycleSignalCommand.model_validate({"action": "cancel_requested", **payload})
        self._cancelled_operation_ids.add(command.operation_id)
        self._active_signals.append("cancel_requested")
        self._latest_operation_id = command.operation_id

    @workflow.query(name="get_current_status")
    def get_current_status(self) -> dict[str, object]:
        return self._build_snapshot().model_dump()

    @workflow.query(name="get_latest_version_id")
    def get_latest_version_id(self) -> str | None:
        return self._latest_version_id

    @workflow.query(name="get_latest_operation_id")
    def get_latest_operation_id(self) -> str | None:
        return self._latest_operation_id
