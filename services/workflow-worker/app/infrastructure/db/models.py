from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, Float, Integer, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import Uuid


class Base(DeclarativeBase):
    pass


class OperationRecord(Base):
    __tablename__ = "operations"
    __table_args__ = {"schema": "audit"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    kind: Mapped[str] = mapped_column(String(60), nullable=False)
    target_type: Mapped[str] = mapped_column(String(40), nullable=False)
    target_id: Mapped[str] = mapped_column(String(120), nullable=False)
    workflow_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    stage: Mapped[str | None] = mapped_column(String(80), nullable=True)
    progress: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(120), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    requested_by: Mapped[str] = mapped_column(String(120), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class EventRecord(Base):
    __tablename__ = "events"
    __table_args__ = {"schema": "event_core"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    uncertainty_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    latest_version_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    current_primary_branch_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class EventVersionRecord(Base):
    __tablename__ = "event_versions"
    __table_args__ = {"schema": "event_core"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False, default="system")
    based_on_version_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class EventStateTransitionRecord(Base):
    __tablename__ = "event_state_transitions"
    __table_args__ = {"schema": "event_core"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str] = mapped_column(String(40), nullable=False)
    reason_code: Mapped[str] = mapped_column(String(60), nullable=False)
    reason_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_type: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class EvidenceItemRecord(Base):
    __tablename__ = "evidence_items"
    __table_args__ = {"schema": "evidence"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False)
    source_name: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    content_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    credibility_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class EvidenceClaimRecord(Base):
    __tablename__ = "evidence_claims"
    __table_args__ = {"schema": "evidence"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    evidence_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    claim_type: Mapped[str] = mapped_column(String(40), nullable=False)
    subject_type: Mapped[str] = mapped_column(String(40), nullable=False)
    subject_key: Mapped[str] = mapped_column(String(200), nullable=False)
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    extracted_by: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ScenarioBranchRecord(Base):
    __tablename__ = "scenario_branches"
    __table_args__ = {"schema": "scenario"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    parent_branch_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    branch_kind: Mapped[str] = mapped_column(String(60), nullable=False, default="base")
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
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class BaselineContextSnapshotRecord(Base):
    __tablename__ = "baseline_context_snapshots"
    __table_args__ = {"schema": "analysis"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_version_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    macro_regime: Mapped[str] = mapped_column(String(60), nullable=False, default="unknown")
    expectation_gap: Mapped[float | None] = mapped_column(Float, nullable=True)
    crowding_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    liquidity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    valuation_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    pricing_state_hint: Mapped[str] = mapped_column(String(60), nullable=False, default="unknown")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class GroupReactionRecord(Base):
    __tablename__ = "group_reactions"
    __table_args__ = {"schema": "analysis"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_version_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    branch_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    group_code: Mapped[str] = mapped_column(String(120), nullable=False)
    group_state: Mapped[str | None] = mapped_column(String(80), nullable=True)
    stance: Mapped[str] = mapped_column(String(80), nullable=False)
    reaction_window: Mapped[str] = mapped_column(String(20), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    expected_actions: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    impact_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class PricingStateAssessmentRecord(Base):
    __tablename__ = "pricing_state_assessments"
    __table_args__ = {"schema": "analysis"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_version_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    branch_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    state: Mapped[str] = mapped_column(String(60), nullable=False)
    squeeze_risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    volatility_shock_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    liquidity_fragility_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    stop_out_risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class MarketImpactRecord(Base):
    __tablename__ = "market_impacts"
    __table_args__ = {"schema": "analysis"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_version_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    branch_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    asset_class: Mapped[str] = mapped_column(String(80), nullable=False)
    asset_key: Mapped[str] = mapped_column(String(120), nullable=False)
    horizon: Mapped[str] = mapped_column(String(20), nullable=False)
    price_direction: Mapped[str] = mapped_column(String(40), nullable=False)
    volatility_direction: Mapped[str | None] = mapped_column(String(40), nullable=True)
    liquidity_direction: Mapped[str | None] = mapped_column(String(40), nullable=True)
    correlation_shift: Mapped[str | None] = mapped_column(String(80), nullable=True)
    heat_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    primary_drivers: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class AdviceCardRecord(Base):
    __tablename__ = "advice_cards"
    __table_args__ = {"schema": "advice"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_version_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    branch_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    output_mode: Mapped[str] = mapped_column(String(40), nullable=False)
    advice_type: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    thesis: Mapped[str] = mapped_column(String, nullable=False)
    time_window: Mapped[str] = mapped_column(String(20), nullable=False)
    trigger_conditions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    exit_conditions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    invalidation_conditions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    major_risks: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    review_status: Mapped[str] = mapped_column(String(40), nullable=False)
    reviewed_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class EventDashboardProjectionRecord(Base):
    __tablename__ = "event_dashboard_projection"
    __table_args__ = (
        UniqueConstraint("event_id", name="uq_event_dashboard_projection_event_id"),
        {"schema": "read_models"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_title: Mapped[str] = mapped_column(String(300), nullable=False)
    event_status: Mapped[str] = mapped_column(String(40), nullable=False)
    latest_version_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    latest_version_no: Mapped[int | None] = mapped_column(Integer, nullable=True)
    primary_branch_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    primary_branch_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    primary_branch_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    uncertainty_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    baseline_summary: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    top_evidence_summary: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    latest_change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class EventWorkbenchProjectionRecord(Base):
    __tablename__ = "event_workbench_projection"
    __table_args__ = (
        UniqueConstraint("event_id", "event_version_id", name="uq_event_workbench_projection_event_version"),
        {"schema": "read_models"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_version_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    branch_tree_summary: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    group_reaction_matrix_summary: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    pricing_state_summary: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    heatmap_summary: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    advice_summary: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class OutboxEventRecord(Base):
    __tablename__ = "outbox_events"
    __table_args__ = {"schema": "audit"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    aggregate_type: Mapped[str] = mapped_column(String(80), nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(120), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditLogRecord(Base):
    __tablename__ = "audit_logs"
    __table_args__ = {"schema": "audit"}

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    target_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    target_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    details: Mapped[dict] = mapped_column("metadata", JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
