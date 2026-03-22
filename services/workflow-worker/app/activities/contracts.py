from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ActivityModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OperationStatusUpdateInput(ActivityModel):
    operation_id: str
    status: str
    stage: str
    progress: int = Field(ge=0, le=100)
    triggered_by: str
    error_code: str | None = None
    error_message: str | None = None


class OperationStatusUpdateResult(ActivityModel):
    operation_id: str
    status: str
    stage: str
    progress: int = Field(ge=0, le=100)


class ProjectionRefreshInput(ActivityModel):
    event_id: str
    event_version_id: str | None = None


class ProjectionRefreshResult(ActivityModel):
    event_id: str
    event_version_id: str | None = None
    dashboard_refreshed: bool = False
    workbench_refreshed: bool = False


class BaselineSnapshotInput(ActivityModel):
    event_id: str
    event_version_id: str
    macro_regime: str = "unknown"
    expectation_gap: float | None = None
    crowding_score: float | None = None
    liquidity_score: float | None = None
    valuation_score: float | None = None
    pricing_state_hint: str = "unknown"
    notes: str | None = None


class BaselineSnapshotResult(ActivityModel):
    event_id: str
    event_version_id: str
    macro_regime: str
    pricing_state_hint: str


class BranchPersistInput(ActivityModel):
    event_id: str
    branch_kind: str = "base"
    name: str
    description: str | None = None


class BranchPersistResult(ActivityModel):
    event_id: str
    branch_id: str
    branch_kind: str


class ExperimentBranchInput(ActivityModel):
    operation_id: str
    event_id: str
    parent_branch_id: str
    base_version_id: str
    name: str
    branch_probability: float
    experiment_payload: dict[str, object] = Field(default_factory=dict)
    triggered_by: str


class ExperimentBranchResult(ActivityModel):
    event_id: str
    branch_id: str
    branch_kind: str


class ExperimentComparePackInput(ActivityModel):
    event_id: str
    branch_id: str
    base_version_id: str
    experiment_payload: dict[str, object] = Field(default_factory=dict)
    triggered_by: str


class ExperimentComparePackResult(ActivityModel):
    event_id: str
    branch_id: str
    base_version_id: str
    group_reaction_count: int = Field(ge=0)
    market_impact_count: int = Field(ge=0)
    pricing_state_written: bool = False


class VersionPersistInput(ActivityModel):
    event_id: str
    based_on_version_id: str | None = None
    source_type: str = "system"
    summary: str | None = None
    change_summary: str | None = None
    triggered_by: str


class VersionPersistResult(ActivityModel):
    event_id: str
    event_version_id: str
    version_no: int = Field(ge=1)


class OutboxMessageInput(ActivityModel):
    workspace_id: str
    event_type: str
    aggregate_type: str
    aggregate_id: str
    payload: dict[str, object] = Field(default_factory=dict)


class OutboxMessageResult(ActivityModel):
    outbox_event_id: str
    event_type: str
    aggregate_id: str


class EvidenceSignalInput(ActivityModel):
    event_id: str
    evidence_ids: list[str] = Field(default_factory=list, min_length=1)
    triggered_by: str


class EvidenceSignalResult(ActivityModel):
    event_id: str
    evidence_count: int = Field(ge=0)
    triggered_by: str


class EventStateChangeInput(ActivityModel):
    event_id: str
    to_status: str
    reason_code: str
    reason_text: str | None = None
    triggered_by: str
    actor_type: str = "workflow"
    actor_id: str | None = None


class EventStateChangeResult(ActivityModel):
    event_id: str
    from_status: str | None = None
    to_status: str
    changed: bool
