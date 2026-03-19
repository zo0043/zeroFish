from __future__ import annotations

from uuid import UUID


def build_event_intake_workflow_id(event_id: UUID) -> str:
    return f"event-intake:{event_id}"


def build_event_lifecycle_workflow_id(event_id: UUID) -> str:
    return f"event-lifecycle:{event_id}"


def build_event_replay_workflow_id(event_id: UUID, operation_id: UUID) -> str:
    return f"event-replay:{event_id}:{operation_id}"


def build_event_experiment_workflow_id(event_id: UUID, operation_id: UUID) -> str:
    return f"experiment-run:{event_id}:{operation_id}"
