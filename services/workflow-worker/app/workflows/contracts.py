from __future__ import annotations

import json

from pydantic import BaseModel, ConfigDict


class WorkflowModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EventIntakeInput(WorkflowModel):
    operation_id: str
    event_id: str
    workspace_id: str
    triggered_by: str
    correlation_id: str | None = None


class EventIntakeResult(WorkflowModel):
    operation_id: str
    event_id: str
    workflow_id: str
    status: str
    event_version_id: str | None = None


class EventReplayInput(WorkflowModel):
    operation_id: str
    event_id: str
    workspace_id: str
    reason_code: str
    triggered_by: str
    correlation_id: str | None = None


class EventReplayResult(WorkflowModel):
    operation_id: str
    event_id: str
    workflow_id: str
    status: str
    event_version_id: str | None = None


class EventExperimentInput(WorkflowModel):
    operation_id: str
    event_id: str
    workspace_id: str
    base_version_id: str
    parent_branch_id: str
    name: str
    branch_probability: float
    experiment_payload: dict[str, object]
    triggered_by: str
    correlation_id: str | None = None

    @classmethod
    def model_validate(cls, obj, *args, **kwargs):
        if isinstance(obj, dict) and isinstance(obj.get("experiment_payload"), str):
            obj = dict(obj)
            obj["experiment_payload"] = json.loads(obj["experiment_payload"])
        return super().model_validate(obj, *args, **kwargs)


class EventExperimentResult(WorkflowModel):
    operation_id: str
    event_id: str
    workflow_id: str
    status: str
    branch_id: str | None = None


class EventLifecycleBootstrapInput(WorkflowModel):
    event_id: str
    workspace_id: str
    triggered_by: str
    correlation_id: str | None = None


class LifecycleSignalCommand(WorkflowModel):
    action: str
    operation_id: str
    triggered_by: str
    reason: str | None = None
    reason_code: str | None = None
    evidence_ids: list[str] = []
    trigger_replay: bool = False
    correlation_id: str | None = None


class LifecycleStatusSnapshot(WorkflowModel):
    event_id: str
    workflow_id: str
    status: str
    active_signals: list[str] = []
