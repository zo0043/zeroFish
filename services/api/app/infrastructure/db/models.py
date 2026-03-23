from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import (
    AdviceType,
    AssetClass,
    BranchKind,
    EvidenceClaimType,
    EvidenceRelationType,
    EvidenceRiskFlag,
    EvidenceSourceType,
    EvidenceSubjectType,
    EventKind,
    EventStatus,
    Horizon,
    MacroRegime,
    OperationStatus,
    OutboxEventType,
    OutputMode,
    PricingStateHint,
    ReviewStatus,
    Severity,
    UncertaintyLevel,
)
from app.infrastructure.db.base import Base, TimestampMixin


class Event(Base, TimestampMixin):
    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("workspace_id", "slug", name="uq_events_workspace_slug"),
        Index("idx_events_workspace_status_updated_at", "workspace_id", "status", "updated_at"),
        Index("idx_events_workspace_kind_started_at", "workspace_id", "kind", "started_at"),
        {"schema": "event_core"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    slug: Mapped[str] = mapped_column(String(320), nullable=False)
    kind: Mapped[EventKind] = mapped_column(
        Enum(EventKind, name="event_kind", native_enum=False),
        nullable=False,
    )
    status: Mapped[EventStatus] = mapped_column(
        Enum(EventStatus, name="event_status", native_enum=False),
        nullable=False,
    )
    severity: Mapped[Severity] = mapped_column(
        Enum(Severity, name="event_severity", native_enum=False),
        nullable=False,
    )
    uncertainty_level: Mapped[UncertaintyLevel] = mapped_column(
        Enum(UncertaintyLevel, name="uncertainty_level", native_enum=False),
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    primary_region: Mapped[str | None] = mapped_column(String(120), nullable=True)
    primary_asset_class: Mapped[str | None] = mapped_column(String(120), nullable=True)
    latest_version_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    current_primary_branch_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    current_baseline_snapshot_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    created_by: Mapped[str] = mapped_column(String(120), nullable=False)

    versions: Mapped[list["EventVersion"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    state_transitions: Mapped[list["EventStateTransition"]] = relationship(
        back_populates="event",
        cascade="all, delete-orphan",
    )
    branches: Mapped[list["ScenarioBranch"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    evidence_claims: Mapped[list["EvidenceClaim"]] = relationship(back_populates="event")
    baseline_context_snapshots: Mapped[list["BaselineContextSnapshot"]] = relationship(back_populates="event")
    group_state_snapshots: Mapped[list["GroupStateSnapshot"]] = relationship(back_populates="event")
    group_reactions: Mapped[list["GroupReaction"]] = relationship(back_populates="event")
    narrative_clusters: Mapped[list["NarrativeCluster"]] = relationship(back_populates="event")
    pricing_state_assessments: Mapped[list["PricingStateAssessment"]] = relationship(back_populates="event")
    market_impacts: Mapped[list["MarketImpact"]] = relationship(back_populates="event")
    advice_cards: Mapped[list["AdviceCard"]] = relationship(back_populates="event")
    dashboard_projection: Mapped["EventDashboardProjection | None"] = relationship(back_populates="event")
    workbench_projections: Mapped[list["EventWorkbenchProjection"]] = relationship(back_populates="event")


class EventStateTransition(Base):
    __tablename__ = "event_state_transitions"
    __table_args__ = (
        Index("idx_event_state_transitions_event_created_at", "event_id", "created_at"),
        {"schema": "event_core"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    from_status: Mapped[EventStatus | None] = mapped_column(
        Enum(EventStatus, name="event_status", native_enum=False),
        nullable=True,
    )
    to_status: Mapped[EventStatus] = mapped_column(
        Enum(EventStatus, name="event_status", native_enum=False),
        nullable=False,
    )
    reason_code: Mapped[str] = mapped_column(String(60), nullable=False)
    reason_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_type: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    event: Mapped[Event] = relationship(back_populates="state_transitions")


class EventVersion(Base):
    __tablename__ = "event_versions"
    __table_args__ = (
        UniqueConstraint("event_id", "version_no", name="uq_event_versions_event_version_no"),
        Index("idx_event_versions_event_created_at_desc", "event_id", "created_at"),
        {"schema": "event_core"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False)
    based_on_version_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    event: Mapped[Event] = relationship(back_populates="versions")
    baseline_context_snapshots: Mapped[list["BaselineContextSnapshot"]] = relationship(back_populates="event_version")
    group_state_snapshots: Mapped[list["GroupStateSnapshot"]] = relationship(back_populates="event_version")
    group_reactions: Mapped[list["GroupReaction"]] = relationship(back_populates="event_version")
    narrative_clusters: Mapped[list["NarrativeCluster"]] = relationship(back_populates="event_version")
    pricing_state_assessments: Mapped[list["PricingStateAssessment"]] = relationship(back_populates="event_version")
    market_impacts: Mapped[list["MarketImpact"]] = relationship(back_populates="event_version")
    advice_cards: Mapped[list["AdviceCard"]] = relationship(back_populates="event_version")
    workbench_projections: Mapped[list["EventWorkbenchProjection"]] = relationship(back_populates="event_version")


class ScenarioBranch(Base, TimestampMixin):
    __tablename__ = "scenario_branches"
    __table_args__ = (
        Index("idx_branches_event_parent", "event_id", "parent_branch_id"),
        Index("idx_branches_event_primary", "event_id", "is_primary"),
        {"schema": "scenario"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    parent_branch_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scenario.scenario_branches.id", ondelete="SET NULL"),
        nullable=True,
    )
    branch_kind: Mapped[BranchKind] = mapped_column(
        Enum(BranchKind, name="branch_kind", native_enum=False),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    branch_depth: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    trigger_conditions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    invalidation_conditions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    time_window: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    current_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    event: Mapped[Event] = relationship(back_populates="branches")
    parent_branch: Mapped["ScenarioBranch | None"] = relationship(
        remote_side=[id],
        back_populates="children",
    )
    children: Mapped[list["ScenarioBranch"]] = relationship(back_populates="parent_branch")
    group_state_snapshots: Mapped[list["GroupStateSnapshot"]] = relationship(back_populates="branch")
    group_reactions: Mapped[list["GroupReaction"]] = relationship(back_populates="branch")
    pricing_state_assessments: Mapped[list["PricingStateAssessment"]] = relationship(back_populates="branch")
    market_impacts: Mapped[list["MarketImpact"]] = relationship(back_populates="branch")
    advice_cards: Mapped[list["AdviceCard"]] = relationship(back_populates="branch")


class Operation(Base, TimestampMixin):
    __tablename__ = "operations"
    __table_args__ = (
        Index("idx_operations_target", "target_type", "target_id"),
        Index("idx_operations_status_created_at", "status", "created_at"),
        UniqueConstraint("idempotency_key", name="uq_operations_idempotency_key"),
        {"schema": "audit"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    kind: Mapped[str] = mapped_column(String(60), nullable=False)
    target_type: Mapped[str] = mapped_column(String(40), nullable=False)
    target_id: Mapped[str] = mapped_column(String(120), nullable=False)
    workflow_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[OperationStatus] = mapped_column(
        Enum(OperationStatus, name="operation_status", native_enum=False),
        nullable=False,
    )
    stage: Mapped[str | None] = mapped_column(String(80), nullable=True)
    progress: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(120), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    requested_by: Mapped[str] = mapped_column(String(120), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(200), nullable=True)


class EvidenceItem(Base, TimestampMixin):
    __tablename__ = "evidence_items"
    __table_args__ = (
        Index("idx_evidence_workspace_source_published_at", "workspace_id", "source_type", "published_at"),
        Index("idx_evidence_content_hash", "content_hash"),
        Index("idx_evidence_external_id", "external_id"),
        {"schema": "evidence"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    source_type: Mapped[EvidenceSourceType] = mapped_column(
        Enum(EvidenceSourceType, name="evidence_source_type", native_enum=False),
        nullable=False,
    )
    source_name: Mapped[str] = mapped_column(String(160), nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    content_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    language: Mapped[str | None] = mapped_column(String(24), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    credibility_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    freshness_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    risk_flag: Mapped[EvidenceRiskFlag] = mapped_column(
        Enum(EvidenceRiskFlag, name="evidence_risk_flag", native_enum=False),
        nullable=False,
        default=EvidenceRiskFlag.NORMAL,
    )
    object_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    claims: Mapped[list["EvidenceClaim"]] = relationship(back_populates="evidence_item", cascade="all, delete-orphan")


class EvidenceClaim(Base):
    __tablename__ = "evidence_claims"
    __table_args__ = (
        Index("idx_evidence_claims_event_created_at", "event_id", "created_at"),
        Index("idx_evidence_claims_evidence_created_at", "evidence_id", "created_at"),
        {"schema": "evidence"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    evidence_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence.evidence_items.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="SET NULL"),
        nullable=True,
    )
    claim_type: Mapped[EvidenceClaimType] = mapped_column(
        Enum(EvidenceClaimType, name="evidence_claim_type", native_enum=False),
        nullable=False,
    )
    subject_type: Mapped[EvidenceSubjectType] = mapped_column(
        Enum(EvidenceSubjectType, name="evidence_subject_type", native_enum=False),
        nullable=False,
    )
    subject_key: Mapped[str] = mapped_column(String(200), nullable=False)
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    extracted_by: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    evidence_item: Mapped[EvidenceItem] = relationship(back_populates="claims")
    event: Mapped[Event | None] = relationship(back_populates="evidence_claims")


class EvidenceClaimRelation(Base):
    __tablename__ = "evidence_claim_relations"
    __table_args__ = (
        UniqueConstraint(
            "source_claim_id",
            "target_claim_id",
            "relation_type",
            name="uq_evidence_claim_relations_unique_edge",
        ),
        {"schema": "evidence"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    source_claim_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence.evidence_claims.id", ondelete="CASCADE"),
        nullable=False,
    )
    target_claim_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence.evidence_claims.id", ondelete="CASCADE"),
        nullable=False,
    )
    relation_type: Mapped[EvidenceRelationType] = mapped_column(
        Enum(EvidenceRelationType, name="evidence_relation_type", native_enum=False),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class BaselineContextSnapshot(Base, TimestampMixin):
    __tablename__ = "baseline_context_snapshots"
    __table_args__ = (
        Index("idx_baseline_snapshots_event_version", "event_id", "event_version_id"),
        {"schema": "analysis"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.event_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    macro_regime: Mapped[MacroRegime] = mapped_column(
        Enum(MacroRegime, name="macro_regime", native_enum=False),
        nullable=False,
        default=MacroRegime.UNKNOWN,
    )
    expectation_gap: Mapped[float | None] = mapped_column(Float, nullable=True)
    crowding_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    liquidity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    valuation_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    pricing_state_hint: Mapped[PricingStateHint] = mapped_column(
        Enum(PricingStateHint, name="pricing_state_hint", native_enum=False),
        nullable=False,
        default=PricingStateHint.UNKNOWN,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    event: Mapped[Event] = relationship(back_populates="baseline_context_snapshots")
    event_version: Mapped[EventVersion] = relationship(back_populates="baseline_context_snapshots")


class GroupTemplate(Base, TimestampMixin):
    __tablename__ = "group_templates"
    __table_args__ = (
        UniqueConstraint("group_code", name="uq_group_templates_group_code"),
        Index("idx_group_templates_is_active", "is_active"),
        {"schema": "analysis"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    group_code: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    risk_preference: Mapped[str] = mapped_column(String(120), nullable=False)
    information_access: Mapped[str] = mapped_column(String(160), nullable=False)
    reaction_lag: Mapped[Horizon] = mapped_column(
        Enum(Horizon, name="horizon", native_enum=False),
        nullable=False,
    )
    constraints: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    error_patterns: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    amplifier_role: Mapped[str | None] = mapped_column(String(160), nullable=True)
    template_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    state_snapshots: Mapped[list["GroupStateSnapshot"]] = relationship(back_populates="group_template")
    reactions: Mapped[list["GroupReaction"]] = relationship(back_populates="group_template")


class GroupStateSnapshot(Base, TimestampMixin):
    __tablename__ = "group_state_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "event_version_id",
            "branch_id",
            "group_code",
            name="uq_group_state_snapshots_version_branch_group",
        ),
        Index("idx_group_state_snapshots_event_version", "event_id", "event_version_id"),
        {"schema": "analysis"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.event_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scenario.scenario_branches.id", ondelete="CASCADE"),
        nullable=False,
    )
    group_template_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis.group_templates.id", ondelete="RESTRICT"),
        nullable=False,
    )
    group_code: Mapped[str] = mapped_column(String(80), nullable=False)
    group_state: Mapped[str | None] = mapped_column(String(160), nullable=True)
    crowding_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    forced_action_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    constraints: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    reaction_window: Mapped[Horizon] = mapped_column(
        Enum(Horizon, name="horizon", native_enum=False),
        nullable=False,
    )
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    event: Mapped[Event] = relationship(back_populates="group_state_snapshots")
    event_version: Mapped[EventVersion] = relationship(back_populates="group_state_snapshots")
    branch: Mapped[ScenarioBranch] = relationship(back_populates="group_state_snapshots")
    group_template: Mapped[GroupTemplate] = relationship(back_populates="state_snapshots")
    reactions: Mapped[list["GroupReaction"]] = relationship(back_populates="group_state_snapshot")


class GroupReaction(Base):
    __tablename__ = "group_reactions"
    __table_args__ = (
        UniqueConstraint(
            "event_version_id",
            "branch_id",
            "group_code",
            "reaction_window",
            name="uq_group_reactions_version_branch_group_window",
        ),
        Index("idx_group_reactions_event_version", "event_id", "event_version_id"),
        {"schema": "analysis"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.event_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scenario.scenario_branches.id", ondelete="CASCADE"),
        nullable=False,
    )
    group_template_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis.group_templates.id", ondelete="RESTRICT"),
        nullable=False,
    )
    group_code: Mapped[str] = mapped_column(String(80), nullable=False)
    group_state_snapshot_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis.group_state_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    group_state: Mapped[str | None] = mapped_column(String(160), nullable=True)
    stance: Mapped[str] = mapped_column(String(80), nullable=False)
    reaction_window: Mapped[Horizon] = mapped_column(
        Enum(Horizon, name="horizon", native_enum=False),
        nullable=False,
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    forced_action_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    trigger_conditions: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    constraints: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    expected_actions: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    impact_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    event: Mapped[Event] = relationship(back_populates="group_reactions")
    event_version: Mapped[EventVersion] = relationship(back_populates="group_reactions")
    branch: Mapped[ScenarioBranch] = relationship(back_populates="group_reactions")
    group_template: Mapped[GroupTemplate] = relationship(back_populates="reactions")
    group_state_snapshot: Mapped[GroupStateSnapshot] = relationship(back_populates="reactions")


class NarrativeCluster(Base):
    __tablename__ = "narrative_clusters"
    __table_args__ = (
        Index("idx_narrative_clusters_event_version", "event_id", "event_version_id"),
        {"schema": "analysis"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.event_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    label: Mapped[str] = mapped_column(String(200), nullable=False)
    cluster_kind: Mapped[str] = mapped_column(String(40), nullable=False)
    prominence_score: Mapped[float] = mapped_column(Float, nullable=False)
    velocity_score: Mapped[float] = mapped_column(Float, nullable=False)
    source_diversity_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_flag: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    event: Mapped[Event] = relationship(back_populates="narrative_clusters")
    event_version: Mapped[EventVersion] = relationship(back_populates="narrative_clusters")


class PricingStateAssessment(Base):
    __tablename__ = "pricing_state_assessments"
    __table_args__ = (
        UniqueConstraint("event_version_id", "branch_id", name="uq_pricing_state_assessments_version_branch"),
        Index("idx_pricing_state_assessments_event_version", "event_id", "event_version_id"),
        {"schema": "analysis"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.event_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scenario.scenario_branches.id", ondelete="CASCADE"),
        nullable=False,
    )
    state: Mapped[PricingStateHint] = mapped_column(
        Enum(PricingStateHint, name="pricing_state_hint", native_enum=False),
        nullable=False,
    )
    squeeze_risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    volatility_shock_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    liquidity_fragility_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    stop_out_risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    event: Mapped[Event] = relationship(back_populates="pricing_state_assessments")
    event_version: Mapped[EventVersion] = relationship(back_populates="pricing_state_assessments")
    branch: Mapped[ScenarioBranch] = relationship(back_populates="pricing_state_assessments")


class MarketImpact(Base):
    __tablename__ = "market_impacts"
    __table_args__ = (
        UniqueConstraint(
            "event_version_id",
            "branch_id",
            "asset_class",
            "asset_key",
            "horizon",
            name="uq_market_impacts_version_branch_asset_horizon",
        ),
        Index("idx_market_impacts_event_version", "event_id", "event_version_id"),
        {"schema": "analysis"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.event_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scenario.scenario_branches.id", ondelete="CASCADE"),
        nullable=False,
    )
    asset_class: Mapped[AssetClass] = mapped_column(
        Enum(AssetClass, name="asset_class", native_enum=False),
        nullable=False,
    )
    asset_key: Mapped[str] = mapped_column(String(120), nullable=False)
    horizon: Mapped[Horizon] = mapped_column(
        Enum(Horizon, name="horizon", native_enum=False),
        nullable=False,
    )
    price_direction: Mapped[str] = mapped_column(String(40), nullable=False)
    volatility_direction: Mapped[str] = mapped_column(String(40), nullable=False)
    liquidity_direction: Mapped[str] = mapped_column(String(40), nullable=False)
    correlation_shift: Mapped[str | None] = mapped_column(String(80), nullable=True)
    heat_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    primary_drivers: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    event: Mapped[Event] = relationship(back_populates="market_impacts")
    event_version: Mapped[EventVersion] = relationship(back_populates="market_impacts")
    branch: Mapped[ScenarioBranch] = relationship(back_populates="market_impacts")


class AdviceCard(Base, TimestampMixin):
    __tablename__ = "advice_cards"
    __table_args__ = (
        Index("idx_advice_event_version_mode", "event_id", "event_version_id", "output_mode"),
        Index("idx_advice_review_status_created_at", "review_status", "created_at"),
        {"schema": "advice"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.event_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    branch_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scenario.scenario_branches.id", ondelete="SET NULL"),
        nullable=True,
    )
    output_mode: Mapped[OutputMode] = mapped_column(
        Enum(OutputMode, name="output_mode", native_enum=False),
        nullable=False,
    )
    advice_type: Mapped[AdviceType] = mapped_column(
        Enum(AdviceType, name="advice_type", native_enum=False),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    thesis: Mapped[str] = mapped_column(Text, nullable=False)
    time_window: Mapped[Horizon] = mapped_column(
        Enum(Horizon, name="horizon", native_enum=False),
        nullable=False,
    )
    trigger_conditions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    exit_conditions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    invalidation_conditions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    major_risks: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    review_status: Mapped[ReviewStatus] = mapped_column(
        Enum(ReviewStatus, name="review_status", native_enum=False),
        nullable=False,
        default=ReviewStatus.DRAFT,
    )
    reviewed_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    event: Mapped[Event] = relationship(back_populates="advice_cards")
    event_version: Mapped[EventVersion] = relationship(back_populates="advice_cards")
    branch: Mapped[ScenarioBranch | None] = relationship(back_populates="advice_cards")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("idx_audit_logs_workspace_created_at", "workspace_id", "created_at"),
        Index("idx_audit_logs_target", "target_type", "target_id"),
        {"schema": "audit"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    target_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    target_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    details: Mapped[dict] = mapped_column("metadata", JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    __table_args__ = (
        Index("idx_outbox_events_publish_cursor", "published_at", "created_at"),
        Index("idx_outbox_events_aggregate", "aggregate_type", "aggregate_id"),
        {"schema": "audit"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_type: Mapped[OutboxEventType] = mapped_column(
        Enum(OutboxEventType, name="outbox_event_type", native_enum=False),
        nullable=False,
    )
    aggregate_type: Mapped[str] = mapped_column(String(80), nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(120), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class EventDashboardProjection(Base, TimestampMixin):
    __tablename__ = "event_dashboard_projection"
    __table_args__ = (
        UniqueConstraint("event_id", name="uq_event_dashboard_projection_event_id"),
        Index("idx_event_dashboard_projection_workspace_updated_at", "workspace_id", "updated_at"),
        {"schema": "read_models"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_title: Mapped[str] = mapped_column(String(300), nullable=False)
    event_status: Mapped[EventStatus] = mapped_column(
        Enum(EventStatus, name="event_status", native_enum=False),
        nullable=False,
    )
    latest_version_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    latest_version_no: Mapped[int | None] = mapped_column(Integer, nullable=True)
    primary_branch_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    primary_branch_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    primary_branch_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    uncertainty_level: Mapped[UncertaintyLevel | None] = mapped_column(
        Enum(UncertaintyLevel, name="uncertainty_level", native_enum=False),
        nullable=True,
    )
    baseline_summary: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    top_evidence_summary: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    latest_change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    event: Mapped[Event] = relationship(back_populates="dashboard_projection")


class EventWorkbenchProjection(Base, TimestampMixin):
    __tablename__ = "event_workbench_projection"
    __table_args__ = (
        UniqueConstraint("event_id", "event_version_id", name="uq_event_workbench_projection_event_version"),
        Index("idx_event_workbench_projection_workspace_updated_at", "workspace_id", "updated_at"),
        {"schema": "read_models"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.events.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_version_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("event_core.event_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    branch_tree_summary: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    group_reaction_matrix_summary: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    pricing_state_summary: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    heatmap_summary: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    advice_summary: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)

    event: Mapped[Event] = relationship(back_populates="workbench_projections")
    event_version: Mapped[EventVersion] = relationship(back_populates="workbench_projections")
