from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums import (
    AdviceType,
    AssetClass,
    BranchKind,
    EvidenceClaimType,
    EvidenceRiskFlag,
    EvidenceSourceType,
    EvidenceSubjectType,
    EventKind,
    EventStatus,
    Horizon,
    OperationStatus,
    OutputMode,
    ReviewStatus,
    Severity,
    UncertaintyLevel,
)


class ApiModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        use_enum_values=True,
        from_attributes=True,
    )


class PaginationMeta(ApiModel):
    next_cursor: str | None = None
    has_more: bool


class ErrorResponse(ApiModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    request_id: str


class AcceptedOperationResponse(ApiModel):
    operation_id: UUID
    event_id: UUID | None = None
    workflow_id: str | None = None
    status: OperationStatus = OperationStatus.ACCEPTED


class EventListItem(ApiModel):
    id: UUID
    title: str
    kind: EventKind
    status: EventStatus
    severity: Severity
    uncertainty_level: UncertaintyLevel
    primary_region: str | None = None
    primary_asset_class: str | None = None
    latest_version_id: UUID | None = None
    current_primary_branch_id: UUID | None = None
    updated_at: datetime


class EventListResponse(ApiModel):
    items: list[EventListItem]
    meta: PaginationMeta


class EventResource(ApiModel):
    id: UUID
    workspace_id: UUID
    title: str
    slug: str
    kind: EventKind
    status: EventStatus
    severity: Severity
    uncertainty_level: UncertaintyLevel
    started_at: datetime | None = None
    primary_region: str | None = None
    primary_asset_class: str | None = None
    latest_version_id: UUID | None = None
    current_baseline_snapshot_id: UUID | None = None
    current_primary_branch_id: UUID | None = None
    created_at: datetime
    updated_at: datetime


class DashboardBaseline(ApiModel):
    macro_regime: str | None = None
    expectation_gap: float | None = None
    crowding_score: float | None = None
    liquidity_score: float | None = None
    pricing_state_hint: str | None = None


class DashboardPrimaryBranch(ApiModel):
    id: UUID | None = None
    name: str | None = None
    probability: float | None = None
    confidence: float | None = None


class DashboardEvidenceItem(ApiModel):
    id: UUID
    source_type: str
    title: str | None = None
    published_at: datetime | None = None
    credibility_score: float


class EventDashboardResponse(ApiModel):
    event: EventListItem
    baseline: DashboardBaseline
    primary_branch: DashboardPrimaryBranch
    top_evidence: list[DashboardEvidenceItem] = Field(default_factory=list)
    last_change_summary: str | None = None


class BranchTreeNode(ApiModel):
    class CompareContext(ApiModel):
        branch_id: UUID
        version_id: UUID

    id: UUID
    name: str
    branch_kind: BranchKind
    branch_depth: int
    is_primary: bool
    is_active: bool
    probability: float | None = None
    confidence: float | None = None
    compare_context: CompareContext | None = None
    children: list["BranchTreeNode"] = Field(default_factory=list)


class GroupMatrixRow(ApiModel):
    group_code: str
    group_state: str | None = None
    T1D: str | None = None
    T3D: str | None = None
    T2W: str | None = None
    T1M: str | None = None


class WorkbenchPricingState(ApiModel):
    state: str
    squeeze_risk_score: float | None = None
    liquidity_fragility_score: float | None = None


class HeatmapItem(ApiModel):
    asset_key: str
    horizon: Horizon
    heat_score: float | None = None
    price_direction: str


class AdviceSummaryItem(ApiModel):
    id: UUID
    type: AdviceType
    title: str
    confidence: float
    review_status: ReviewStatus


class NarrativeClusterResponse(ApiModel):
    id: UUID
    label: str
    cluster_kind: str
    prominence_score: float
    velocity_score: float
    source_diversity_score: float
    risk_flag: str


class NarrativeClusterListResponse(ApiModel):
    items: list[NarrativeClusterResponse]


class EventWorkbenchResponse(ApiModel):
    event_id: UUID
    version_id: UUID
    branch_tree: BranchTreeNode
    group_matrix: list[GroupMatrixRow] = Field(default_factory=list)
    pricing_state: WorkbenchPricingState | None = None
    heatmap: list[HeatmapItem] = Field(default_factory=list)
    advice_summary: list[AdviceSummaryItem] = Field(default_factory=list)
    narratives: list[NarrativeClusterResponse] = Field(default_factory=list)


class ExperimentCompareSide(ApiModel):
    group_matrix: list[GroupMatrixRow] = Field(default_factory=list)
    pricing_state: PricingStateResponse | None = None
    market_impacts: list[MarketImpact] = Field(default_factory=list)
    advice: list[AdviceCard] = Field(default_factory=list)


class ExperimentCompareStatus(ApiModel):
    compare_ready: bool
    missing_sections: list[str] = Field(default_factory=list)
    message: str | None = None


class EventExperimentCompareResponse(ApiModel):
    event_id: UUID
    version_id: UUID
    baseline_branch: ScenarioBranch
    experiment_branch: ScenarioBranch
    baseline: ExperimentCompareSide
    experiment: ExperimentCompareSide
    status: ExperimentCompareStatus


class TimelineEntry(ApiModel):
    id: UUID
    entry_type: str
    title: str | None = None
    summary: str | None = None
    actor_type: str | None = None
    actor_id: str | None = None
    created_at: datetime


class TimelineResponse(ApiModel):
    items: list[TimelineEntry]
    meta: PaginationMeta


class EventVersion(ApiModel):
    id: UUID
    event_id: UUID
    version_no: int
    source_type: str
    based_on_version_id: UUID | None = None
    summary: str | None = None
    change_summary: str | None = None
    created_by: str | None = None
    created_at: datetime


class EventVersionListResponse(ApiModel):
    items: list[EventVersion]
    meta: PaginationMeta


class ScenarioBranch(ApiModel):
    id: UUID
    event_id: UUID
    parent_branch_id: UUID | None = None
    branch_kind: BranchKind
    name: str
    description: str | None = None
    branch_depth: int
    is_primary: bool
    is_active: bool
    trigger_conditions: dict[str, Any] = Field(default_factory=dict)
    invalidation_conditions: dict[str, Any] = Field(default_factory=dict)
    time_window: dict[str, Any] = Field(default_factory=dict)
    probability: float | None = None
    confidence: float | None = None
    created_at: datetime
    updated_at: datetime


class BranchListResponse(ApiModel):
    items: list[ScenarioBranch]


class GroupReaction(ApiModel):
    id: UUID
    event_id: UUID
    event_version_id: UUID
    branch_id: UUID
    group_template_id: UUID
    group_code: str
    group_state_snapshot_id: UUID
    group_state: str | None = None
    stance: str
    reaction_window: Horizon
    confidence: float
    expected_actions: list[str] = Field(default_factory=list)
    impact_summary: str | None = None
    evidence_summary: str | None = None
    created_at: datetime


class GroupReactionListResponse(ApiModel):
    items: list[GroupReaction]


class PricingStateResponse(ApiModel):
    id: UUID
    event_id: UUID
    event_version_id: UUID
    branch_id: UUID
    state: str
    squeeze_risk_score: float | None = None
    volatility_shock_score: float | None = None
    liquidity_fragility_score: float | None = None
    stop_out_risk_score: float | None = None
    rationale: str | None = None
    created_at: datetime


class MarketImpact(ApiModel):
    id: UUID
    event_id: UUID
    event_version_id: UUID
    branch_id: UUID
    asset_class: AssetClass
    asset_key: str
    horizon: Horizon
    price_direction: str
    volatility_direction: str
    liquidity_direction: str
    correlation_shift: str | None = None
    heat_score: float | None = None
    created_at: datetime


class MarketImpactListResponse(ApiModel):
    items: list[MarketImpact]


class AdviceCard(ApiModel):
    id: UUID
    event_id: UUID
    event_version_id: UUID
    branch_id: UUID | None = None
    output_mode: OutputMode
    advice_type: AdviceType
    title: str
    thesis: str
    time_window: Horizon
    trigger_conditions: dict[str, Any] = Field(default_factory=dict)
    exit_conditions: dict[str, Any] = Field(default_factory=dict)
    invalidation_conditions: dict[str, Any] = Field(default_factory=dict)
    major_risks: list[str] = Field(default_factory=list)
    confidence: float
    review_status: ReviewStatus
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime


class AdviceListResponse(ApiModel):
    items: list[AdviceCard]


class AuditLogEntry(ApiModel):
    id: UUID
    action: str
    actor_type: str
    actor_id: str | None = None
    target_type: str | None = None
    target_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class AuditLogListResponse(ApiModel):
    items: list[AuditLogEntry]
    meta: PaginationMeta


class OperationResponse(ApiModel):
    class CompareContext(ApiModel):
        event_id: UUID
        branch_id: UUID
        version_id: UUID

    id: UUID
    workspace_id: UUID
    kind: str
    target_type: str
    target_id: str
    workflow_id: str | None = None
    status: OperationStatus
    stage: str | None = None
    progress: int | None = None
    error_code: str | None = None
    error_message: str | None = None
    compare_context: CompareContext | None = None
    requested_by: str
    created_at: datetime
    updated_at: datetime


class PortfolioEventImpactItem(ApiModel):
    risk_factor: str
    exposure_direction: str
    exposure_score: float | None = None
    hedge_gap_score: float | None = None
    recommended_action: str | None = None


class PortfolioEventImpactResponse(ApiModel):
    portfolio_id: UUID
    event_id: UUID
    items: list[PortfolioEventImpactItem]


class CreateEventRequest(ApiModel):
    title: str = Field(min_length=3, max_length=300)
    kind: EventKind
    initial_evidence_ids: list[UUID] = Field(default_factory=list)
    manual_hypothesis: str | None = None


class ManualEvidenceInput(ApiModel):
    source_type: EvidenceSourceType = EvidenceSourceType.MANUAL_INPUT
    source_name: str = Field(min_length=1, max_length=160)
    title: str | None = Field(default=None, max_length=500)
    source_url: str | None = Field(default=None, max_length=500)
    external_id: str | None = Field(default=None, max_length=200)
    content: str = Field(min_length=1)
    language: str | None = Field(default=None, max_length=24)
    published_at: datetime | None = None
    claim_text: str | None = None
    claim_type: EvidenceClaimType = EvidenceClaimType.CONTEXTUAL
    subject_type: EvidenceSubjectType = EvidenceSubjectType.EVENT
    subject_key: str | None = Field(default=None, max_length=200)
    credibility_score: float = Field(default=0.5, ge=0, le=1)
    freshness_score: float = Field(default=0.5, ge=0, le=1)
    risk_flag: EvidenceRiskFlag = EvidenceRiskFlag.NORMAL


class AttachEvidenceRequest(ApiModel):
    evidence_ids: list[UUID] = Field(default_factory=list)
    manual_entries: list[ManualEvidenceInput] = Field(default_factory=list)
    trigger_replay: bool = True

    @model_validator(mode="after")
    def validate_non_empty(self) -> "AttachEvidenceRequest":
        if not self.evidence_ids and not self.manual_entries:
            raise ValueError("at least one evidence_id or manual_entry is required")
        return self


class ReEvaluateEventRequest(ApiModel):
    reason_code: str
    evidence_ids: list[UUID] = Field(default_factory=list)
    force_rebuild_baseline: bool = False


class FreezeEventRequest(ApiModel):
    reason: str | None = None


class ResumeEventRequest(ApiModel):
    reason: str | None = None


class CreateBranchRequest(ApiModel):
    parent_branch_id: UUID | None = None
    branch_kind: BranchKind
    name: str
    description: str | None = None
    trigger_conditions: dict[str, Any] = Field(default_factory=dict)
    invalidation_conditions: dict[str, Any] = Field(default_factory=dict)
    time_window: dict[str, Any] = Field(default_factory=dict)
    is_primary: bool = False


class UpdateBranchRequest(ApiModel):
    name: str | None = None
    description: str | None = None
    trigger_conditions: dict[str, Any] | None = None
    invalidation_conditions: dict[str, Any] | None = None
    time_window: dict[str, Any] | None = None
    is_primary: bool | None = None
    is_active: bool | None = None


class ProbabilityOverride(ApiModel):
    branch_id: UUID
    probability: float = Field(ge=0, le=1)


class GenericOverride(ApiModel):
    model_config = ConfigDict(extra="allow")


class CreateExperimentRequest(ApiModel):
    base_version_id: UUID
    name: str
    branch_probability_overrides: list[ProbabilityOverride] = Field(default_factory=list)
    actor_overrides: list[GenericOverride] = Field(default_factory=list)
    group_state_overrides: list[GenericOverride] = Field(default_factory=list)


class ApproveAdviceRequest(ApiModel):
    output_mode: OutputMode
    comment: str | None = None


class RejectAdviceRequest(ApiModel):
    reason: str
    comment: str | None = None


BranchTreeNode.model_rebuild()
