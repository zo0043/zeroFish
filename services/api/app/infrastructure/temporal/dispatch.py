from __future__ import annotations

import json
from inspect import isawaitable
from dataclasses import dataclass
from typing import Awaitable, Callable, Protocol
from uuid import UUID

from app.core.config import get_settings
from app.infrastructure.observability import ensure_correlation_id
from app.infrastructure.temporal.client import get_temporal_client

EVENT_INTAKE_WORKFLOW_NAME = "event-intake"
EVENT_LIFECYCLE_WORKFLOW_NAME = "event-lifecycle"
EVENT_REPLAY_WORKFLOW_NAME = "event-replay"
EVENT_EXPERIMENT_WORKFLOW_NAME = "experiment-run"


def build_event_intake_workflow_id(event_id: UUID) -> str:
    return f"event-intake:{event_id}"


def build_event_lifecycle_workflow_id(event_id: UUID) -> str:
    return f"event-lifecycle:{event_id}"


def build_event_replay_workflow_id(event_id: UUID, operation_id: UUID) -> str:
    return f"event-replay:{event_id}:{operation_id}"


def build_event_experiment_workflow_id(event_id: UUID, operation_id: UUID) -> str:
    return f"experiment-run:{event_id}:{operation_id}"


@dataclass(frozen=True, slots=True)
class WorkflowStartResult:
    workflow_id: str
    run_id: str | None = None


class WorkflowDispatcher(Protocol):
    async def start_event_intake_workflow(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        workspace_id: UUID,
        triggered_by: str,
    ) -> WorkflowStartResult: ...

    async def start_event_replay_workflow(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        workspace_id: UUID,
        reason_code: str,
        triggered_by: str,
    ) -> WorkflowStartResult: ...

    async def start_event_lifecycle_workflow(
        self,
        *,
        event_id: UUID,
        workspace_id: UUID,
        triggered_by: str,
    ) -> WorkflowStartResult: ...

    async def start_event_experiment_workflow(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        workspace_id: UUID,
        base_version_id: UUID,
        parent_branch_id: UUID,
        name: str,
        branch_probability: float,
        experiment_payload: dict[str, object],
        triggered_by: str,
    ) -> WorkflowStartResult: ...

    async def signal_event_lifecycle_add_evidence(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        evidence_ids: list[UUID],
        trigger_replay: bool,
        triggered_by: str,
    ) -> str: ...

    async def signal_event_lifecycle_freeze(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        reason: str | None,
        triggered_by: str,
    ) -> str: ...

    async def signal_event_lifecycle_resume(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        reason: str | None,
        triggered_by: str,
    ) -> str: ...

    async def signal_event_lifecycle_request_replay(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        reason_code: str,
        triggered_by: str,
    ) -> str: ...

    async def signal_event_lifecycle_cancel_requested(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        triggered_by: str,
    ) -> str: ...

    async def cancel_workflow_execution(self, workflow_id: str) -> str: ...


class LocalWorkflowDispatcher:
    async def start_event_intake_workflow(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        workspace_id: UUID,
        triggered_by: str,
    ) -> WorkflowStartResult:
        del operation_id, workspace_id, triggered_by
        return WorkflowStartResult(workflow_id=build_event_intake_workflow_id(event_id))

    async def start_event_replay_workflow(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        workspace_id: UUID,
        reason_code: str,
        triggered_by: str,
    ) -> WorkflowStartResult:
        del workspace_id, reason_code, triggered_by
        return WorkflowStartResult(workflow_id=build_event_replay_workflow_id(event_id, operation_id))

    async def start_event_lifecycle_workflow(
        self,
        *,
        event_id: UUID,
        workspace_id: UUID,
        triggered_by: str,
    ) -> WorkflowStartResult:
        del workspace_id, triggered_by
        return WorkflowStartResult(workflow_id=build_event_lifecycle_workflow_id(event_id))

    async def start_event_experiment_workflow(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        workspace_id: UUID,
        base_version_id: UUID,
        parent_branch_id: UUID,
        name: str,
        branch_probability: float,
        experiment_payload: dict[str, object],
        triggered_by: str,
    ) -> WorkflowStartResult:
        del workspace_id, base_version_id, parent_branch_id, name, branch_probability, experiment_payload, triggered_by
        return WorkflowStartResult(workflow_id=build_event_experiment_workflow_id(event_id, operation_id))

    async def signal_event_lifecycle_add_evidence(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        evidence_ids: list[UUID],
        trigger_replay: bool,
        triggered_by: str,
    ) -> str:
        del operation_id, evidence_ids, trigger_replay, triggered_by
        return build_event_lifecycle_workflow_id(event_id)

    async def signal_event_lifecycle_freeze(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        reason: str | None,
        triggered_by: str,
    ) -> str:
        del operation_id, reason, triggered_by
        return build_event_lifecycle_workflow_id(event_id)

    async def signal_event_lifecycle_resume(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        reason: str | None,
        triggered_by: str,
    ) -> str:
        del operation_id, reason, triggered_by
        return build_event_lifecycle_workflow_id(event_id)

    async def signal_event_lifecycle_request_replay(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        reason_code: str,
        triggered_by: str,
    ) -> str:
        del operation_id, reason_code, triggered_by
        return build_event_lifecycle_workflow_id(event_id)

    async def signal_event_lifecycle_cancel_requested(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        triggered_by: str,
    ) -> str:
        del operation_id, triggered_by
        return build_event_lifecycle_workflow_id(event_id)

    async def cancel_workflow_execution(self, workflow_id: str) -> str:
        return workflow_id


class WorkflowHandleLike(Protocol):
    @property
    def id(self) -> str: ...

    @property
    def first_execution_run_id(self) -> str | None: ...

    async def signal(self, signal: str, arg: dict[str, object]) -> None: ...

    async def cancel(self) -> None: ...


class TemporalClientLike(Protocol):
    async def start_workflow(
        self,
        workflow: str,
        arg: dict[str, str],
        *,
        id: str,
        task_queue: str,
    ) -> WorkflowHandleLike: ...

    def get_workflow_handle(self, workflow_id: str) -> WorkflowHandleLike: ...


class TemporalWorkflowDispatcher:
    def __init__(
        self,
        *,
        client_factory: Callable[[], TemporalClientLike | Awaitable[TemporalClientLike]],
        task_queue: str,
    ) -> None:
        self._client_factory = client_factory
        self._task_queue = task_queue

    async def _get_client(self) -> TemporalClientLike:
        client = self._client_factory()
        if isawaitable(client):
            return await client
        return client

    async def _start_workflow(
        self,
        *,
        workflow_name: str,
        workflow_id: str,
        payload: dict[str, str],
    ) -> WorkflowStartResult:
        client = await self._get_client()
        handle = await client.start_workflow(
            workflow_name,
            payload,
            id=workflow_id,
            task_queue=self._task_queue,
        )
        return WorkflowStartResult(
            workflow_id=handle.id,
            run_id=handle.first_execution_run_id,
        )

    async def _signal_workflow(
        self,
        *,
        workflow_id: str,
        signal_name: str,
        payload: dict[str, object],
    ) -> str:
        client = await self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal(signal_name, payload)
        return workflow_id

    async def cancel_workflow_execution(self, workflow_id: str) -> str:
        client = await self._get_client()
        handle = client.get_workflow_handle(workflow_id)
        await handle.cancel()
        return workflow_id

    async def start_event_intake_workflow(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        workspace_id: UUID,
        triggered_by: str,
    ) -> WorkflowStartResult:
        workflow_id = build_event_intake_workflow_id(event_id)
        correlation_id = ensure_correlation_id()
        return await self._start_workflow(
            workflow_name=EVENT_INTAKE_WORKFLOW_NAME,
            workflow_id=workflow_id,
            payload={
                "operation_id": str(operation_id),
                "event_id": str(event_id),
                "workspace_id": str(workspace_id),
                "triggered_by": triggered_by,
                "correlation_id": correlation_id,
            },
        )

    async def start_event_replay_workflow(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        workspace_id: UUID,
        reason_code: str,
        triggered_by: str,
    ) -> WorkflowStartResult:
        workflow_id = build_event_replay_workflow_id(event_id, operation_id)
        correlation_id = ensure_correlation_id()
        return await self._start_workflow(
            workflow_name=EVENT_REPLAY_WORKFLOW_NAME,
            workflow_id=workflow_id,
            payload={
                "operation_id": str(operation_id),
                "event_id": str(event_id),
                "workspace_id": str(workspace_id),
                "reason_code": reason_code,
                "triggered_by": triggered_by,
                "correlation_id": correlation_id,
            },
        )

    async def start_event_lifecycle_workflow(
        self,
        *,
        event_id: UUID,
        workspace_id: UUID,
        triggered_by: str,
    ) -> WorkflowStartResult:
        workflow_id = build_event_lifecycle_workflow_id(event_id)
        correlation_id = ensure_correlation_id()
        return await self._start_workflow(
            workflow_name=EVENT_LIFECYCLE_WORKFLOW_NAME,
            workflow_id=workflow_id,
            payload={
                "event_id": str(event_id),
                "workspace_id": str(workspace_id),
                "triggered_by": triggered_by,
                "correlation_id": correlation_id,
            },
        )

    async def start_event_experiment_workflow(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        workspace_id: UUID,
        base_version_id: UUID,
        parent_branch_id: UUID,
        name: str,
        branch_probability: float,
        experiment_payload: dict[str, object],
        triggered_by: str,
    ) -> WorkflowStartResult:
        workflow_id = build_event_experiment_workflow_id(event_id, operation_id)
        correlation_id = ensure_correlation_id()
        return await self._start_workflow(
            workflow_name=EVENT_EXPERIMENT_WORKFLOW_NAME,
            workflow_id=workflow_id,
            payload={
                "operation_id": str(operation_id),
                "event_id": str(event_id),
                "workspace_id": str(workspace_id),
                "base_version_id": str(base_version_id),
                "parent_branch_id": str(parent_branch_id),
                "name": name,
                "branch_probability": str(branch_probability),
                "experiment_payload": json.dumps(experiment_payload),
                "triggered_by": triggered_by,
                "correlation_id": correlation_id,
            },
        )

    async def signal_event_lifecycle_add_evidence(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        evidence_ids: list[UUID],
        trigger_replay: bool,
        triggered_by: str,
    ) -> str:
        correlation_id = ensure_correlation_id()
        return await self._signal_workflow(
            workflow_id=build_event_lifecycle_workflow_id(event_id),
            signal_name="add_evidence",
            payload={
                "operation_id": str(operation_id),
                "evidence_ids": [str(evidence_id) for evidence_id in evidence_ids],
                "trigger_replay": trigger_replay,
                "triggered_by": triggered_by,
                "correlation_id": correlation_id,
            },
        )

    async def signal_event_lifecycle_freeze(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        reason: str | None,
        triggered_by: str,
    ) -> str:
        correlation_id = ensure_correlation_id()
        return await self._signal_workflow(
            workflow_id=build_event_lifecycle_workflow_id(event_id),
            signal_name="freeze_event",
            payload={
                "operation_id": str(operation_id),
                "reason": reason,
                "triggered_by": triggered_by,
                "correlation_id": correlation_id,
            },
        )

    async def signal_event_lifecycle_resume(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        reason: str | None,
        triggered_by: str,
    ) -> str:
        correlation_id = ensure_correlation_id()
        return await self._signal_workflow(
            workflow_id=build_event_lifecycle_workflow_id(event_id),
            signal_name="resume_event",
            payload={
                "operation_id": str(operation_id),
                "reason": reason,
                "triggered_by": triggered_by,
                "correlation_id": correlation_id,
            },
        )

    async def signal_event_lifecycle_request_replay(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        reason_code: str,
        triggered_by: str,
    ) -> str:
        correlation_id = ensure_correlation_id()
        return await self._signal_workflow(
            workflow_id=build_event_lifecycle_workflow_id(event_id),
            signal_name="request_replay",
            payload={
                "operation_id": str(operation_id),
                "reason_code": reason_code,
                "triggered_by": triggered_by,
                "correlation_id": correlation_id,
            },
        )

    async def signal_event_lifecycle_cancel_requested(
        self,
        *,
        event_id: UUID,
        operation_id: UUID,
        triggered_by: str,
    ) -> str:
        correlation_id = ensure_correlation_id()
        return await self._signal_workflow(
            workflow_id=build_event_lifecycle_workflow_id(event_id),
            signal_name="cancel_requested",
            payload={
                "operation_id": str(operation_id),
                "triggered_by": triggered_by,
                "correlation_id": correlation_id,
            },
        )


def get_workflow_dispatcher() -> WorkflowDispatcher:
    settings = get_settings()
    if settings.temporal_enabled:
        return TemporalWorkflowDispatcher(
            client_factory=get_temporal_client,
            task_queue=settings.temporal_task_queue,
        )
    return LocalWorkflowDispatcher()
