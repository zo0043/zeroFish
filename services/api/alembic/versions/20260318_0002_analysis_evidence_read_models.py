"""analysis, evidence, advice, outbox, and read models

Revision ID: 20260318_0002
Revises: 20260317_0001
Create Date: 2026-03-18 00:00:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260318_0002"
down_revision = "20260317_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE SCHEMA IF NOT EXISTS evidence")
        op.execute("CREATE SCHEMA IF NOT EXISTS analysis")
        op.execute("CREATE SCHEMA IF NOT EXISTS advice")
        op.execute("CREATE SCHEMA IF NOT EXISTS read_models")
        op.execute("CREATE SCHEMA IF NOT EXISTS audit")

    op.create_table(
        "evidence_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column(
            "source_type",
            sa.Enum("official", "news", "social", "market_tick", "research", "manual_input", name="evidence_source_type", native_enum=False),
            nullable=False,
        ),
        sa.Column("source_name", sa.String(length=160), nullable=False),
        sa.Column("external_id", sa.String(length=200), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=True),
        sa.Column("content_hash", sa.String(length=128), nullable=False),
        sa.Column("language", sa.String(length=24), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("credibility_score", sa.Float(), server_default=sa.text("0.5"), nullable=False),
        sa.Column("freshness_score", sa.Float(), server_default=sa.text("0.5"), nullable=False),
        sa.Column(
            "risk_flag",
            sa.Enum("normal", "high_noise", "restricted", name="evidence_risk_flag", native_enum=False),
            server_default="normal",
            nullable=False,
        ),
        sa.Column("object_path", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_evidence_items")),
        schema="evidence",
    )
    op.create_index(
        "idx_evidence_workspace_source_published_at",
        "evidence_items",
        ["workspace_id", "source_type", "published_at"],
        unique=False,
        schema="evidence",
    )
    op.create_index("idx_evidence_content_hash", "evidence_items", ["content_hash"], unique=False, schema="evidence")
    op.create_index("idx_evidence_external_id", "evidence_items", ["external_id"], unique=False, schema="evidence")

    op.create_table(
        "evidence_claims",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=True),
        sa.Column(
            "claim_type",
            sa.Enum("supporting", "counter", "unverified", "retracted", "contextual", name="evidence_claim_type", native_enum=False),
            nullable=False,
        ),
        sa.Column(
            "subject_type",
            sa.Enum("event", "actor", "asset", "narrative", "supply_chain", name="evidence_subject_type", native_enum=False),
            nullable=False,
        ),
        sa.Column("subject_key", sa.String(length=200), nullable=False),
        sa.Column("claim_text", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), server_default=sa.text("0.5"), nullable=False),
        sa.Column("extracted_by", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["evidence_id"], ["evidence.evidence_items.id"], ondelete="CASCADE", name=op.f("fk_evidence_claims_evidence_id_evidence_items")),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="SET NULL", name=op.f("fk_evidence_claims_event_id_events")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_evidence_claims")),
        schema="evidence",
    )
    op.create_index(
        "idx_evidence_claims_event_created_at",
        "evidence_claims",
        ["event_id", "created_at"],
        unique=False,
        schema="evidence",
    )
    op.create_index(
        "idx_evidence_claims_evidence_created_at",
        "evidence_claims",
        ["evidence_id", "created_at"],
        unique=False,
        schema="evidence",
    )

    op.create_table(
        "evidence_claim_relations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_claim_id", sa.Uuid(), nullable=False),
        sa.Column("target_claim_id", sa.Uuid(), nullable=False),
        sa.Column(
            "relation_type",
            sa.Enum("supports", "contradicts", "supersedes", "duplicates", name="evidence_relation_type", native_enum=False),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["source_claim_id"], ["evidence.evidence_claims.id"], ondelete="CASCADE", name=op.f("fk_evidence_claim_relations_source_claim_id_evidence_claims")),
        sa.ForeignKeyConstraint(["target_claim_id"], ["evidence.evidence_claims.id"], ondelete="CASCADE", name=op.f("fk_evidence_claim_relations_target_claim_id_evidence_claims")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_evidence_claim_relations")),
        sa.UniqueConstraint("source_claim_id", "target_claim_id", "relation_type", name="uq_evidence_claim_relations_unique_edge"),
        schema="evidence",
    )

    op.create_table(
        "baseline_context_snapshots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_version_id", sa.Uuid(), nullable=False),
        sa.Column(
            "macro_regime",
            sa.Enum(
                "disinflation",
                "stagflation_risk",
                "growth_scare",
                "policy_easing",
                "policy_tightening",
                "unknown",
                name="macro_regime",
                native_enum=False,
            ),
            server_default="unknown",
            nullable=False,
        ),
        sa.Column("expectation_gap", sa.Float(), nullable=True),
        sa.Column("crowding_score", sa.Float(), nullable=True),
        sa.Column("liquidity_score", sa.Float(), nullable=True),
        sa.Column("valuation_score", sa.Float(), nullable=True),
        sa.Column(
            "pricing_state_hint",
            sa.Enum("unpriced", "partially_priced", "priced", "overpriced", "unknown", name="pricing_state_hint", native_enum=False),
            server_default="unknown",
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("snapshot_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_baseline_context_snapshots_event_id_events")),
        sa.ForeignKeyConstraint(["event_version_id"], ["event_core.event_versions.id"], ondelete="CASCADE", name=op.f("fk_baseline_context_snapshots_event_version_id_event_versions")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_baseline_context_snapshots")),
        schema="analysis",
    )
    op.create_index(
        "idx_baseline_snapshots_event_version",
        "baseline_context_snapshots",
        ["event_id", "event_version_id"],
        unique=False,
        schema="analysis",
    )

    op.create_table(
        "group_templates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("group_code", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("risk_preference", sa.String(length=120), nullable=False),
        sa.Column("information_access", sa.String(length=160), nullable=False),
        sa.Column("reaction_lag", sa.Enum("T1D", "T3D", "T2W", "T1M", name="horizon", native_enum=False), nullable=False),
        sa.Column("constraints", sa.JSON(), nullable=False),
        sa.Column("error_patterns", sa.JSON(), nullable=False),
        sa.Column("amplifier_role", sa.String(length=160), nullable=True),
        sa.Column("template_version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_group_templates")),
        sa.UniqueConstraint("group_code", name="uq_group_templates_group_code"),
        schema="analysis",
    )
    op.create_index("idx_group_templates_is_active", "group_templates", ["is_active"], unique=False, schema="analysis")

    op.create_table(
        "group_state_snapshots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_version_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("group_template_id", sa.Uuid(), nullable=False),
        sa.Column("group_code", sa.String(length=80), nullable=False),
        sa.Column("group_state", sa.String(length=160), nullable=True),
        sa.Column("crowding_score", sa.Float(), nullable=True),
        sa.Column("forced_action_probability", sa.Float(), nullable=True),
        sa.Column("constraints", sa.JSON(), nullable=False),
        sa.Column("reaction_window", sa.Enum("T1D", "T3D", "T2W", "T1M", name="horizon", native_enum=False), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["branch_id"], ["scenario.scenario_branches.id"], ondelete="CASCADE", name=op.f("fk_group_state_snapshots_branch_id_scenario_branches")),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_group_state_snapshots_event_id_events")),
        sa.ForeignKeyConstraint(["event_version_id"], ["event_core.event_versions.id"], ondelete="CASCADE", name=op.f("fk_group_state_snapshots_event_version_id_event_versions")),
        sa.ForeignKeyConstraint(["group_template_id"], ["analysis.group_templates.id"], ondelete="RESTRICT", name=op.f("fk_group_state_snapshots_group_template_id_group_templates")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_group_state_snapshots")),
        sa.UniqueConstraint("event_version_id", "branch_id", "group_code", name="uq_group_state_snapshots_version_branch_group"),
        schema="analysis",
    )
    op.create_index(
        "idx_group_state_snapshots_event_version",
        "group_state_snapshots",
        ["event_id", "event_version_id"],
        unique=False,
        schema="analysis",
    )

    op.create_table(
        "group_reactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_version_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("group_template_id", sa.Uuid(), nullable=False),
        sa.Column("group_code", sa.String(length=80), nullable=False),
        sa.Column("group_state_snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("group_state", sa.String(length=160), nullable=True),
        sa.Column("stance", sa.String(length=80), nullable=False),
        sa.Column("reaction_window", sa.Enum("T1D", "T3D", "T2W", "T1M", name="horizon", native_enum=False), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("forced_action_probability", sa.Float(), nullable=True),
        sa.Column("trigger_conditions", sa.JSON(), nullable=False),
        sa.Column("constraints", sa.JSON(), nullable=False),
        sa.Column("expected_actions", sa.JSON(), nullable=False),
        sa.Column("impact_summary", sa.Text(), nullable=True),
        sa.Column("evidence_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["branch_id"], ["scenario.scenario_branches.id"], ondelete="CASCADE", name=op.f("fk_group_reactions_branch_id_scenario_branches")),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_group_reactions_event_id_events")),
        sa.ForeignKeyConstraint(["event_version_id"], ["event_core.event_versions.id"], ondelete="CASCADE", name=op.f("fk_group_reactions_event_version_id_event_versions")),
        sa.ForeignKeyConstraint(["group_state_snapshot_id"], ["analysis.group_state_snapshots.id"], ondelete="CASCADE", name=op.f("fk_group_reactions_group_state_snapshot_id_group_state_snapshots")),
        sa.ForeignKeyConstraint(["group_template_id"], ["analysis.group_templates.id"], ondelete="RESTRICT", name=op.f("fk_group_reactions_group_template_id_group_templates")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_group_reactions")),
        sa.UniqueConstraint("event_version_id", "branch_id", "group_code", "reaction_window", name="uq_group_reactions_version_branch_group_window"),
        schema="analysis",
    )
    op.create_index(
        "idx_group_reactions_event_version",
        "group_reactions",
        ["event_id", "event_version_id"],
        unique=False,
        schema="analysis",
    )

    op.create_table(
        "pricing_state_assessments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_version_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("state", sa.Enum("unpriced", "partially_priced", "priced", "overpriced", "unknown", name="pricing_state_hint", native_enum=False), nullable=False),
        sa.Column("squeeze_risk_score", sa.Float(), nullable=True),
        sa.Column("volatility_shock_score", sa.Float(), nullable=True),
        sa.Column("liquidity_fragility_score", sa.Float(), nullable=True),
        sa.Column("stop_out_risk_score", sa.Float(), nullable=True),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["branch_id"], ["scenario.scenario_branches.id"], ondelete="CASCADE", name=op.f("fk_pricing_state_assessments_branch_id_scenario_branches")),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_pricing_state_assessments_event_id_events")),
        sa.ForeignKeyConstraint(["event_version_id"], ["event_core.event_versions.id"], ondelete="CASCADE", name=op.f("fk_pricing_state_assessments_event_version_id_event_versions")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pricing_state_assessments")),
        sa.UniqueConstraint("event_version_id", "branch_id", name="uq_pricing_state_assessments_version_branch"),
        schema="analysis",
    )
    op.create_index(
        "idx_pricing_state_assessments_event_version",
        "pricing_state_assessments",
        ["event_id", "event_version_id"],
        unique=False,
        schema="analysis",
    )

    op.create_table(
        "market_impacts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_version_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("asset_class", sa.Enum("rates", "fx", "equity", "commodity", "gold", "credit", "regional_risk_asset", name="asset_class", native_enum=False), nullable=False),
        sa.Column("asset_key", sa.String(length=120), nullable=False),
        sa.Column("horizon", sa.Enum("T1D", "T3D", "T2W", "T1M", name="horizon", native_enum=False), nullable=False),
        sa.Column("price_direction", sa.String(length=40), nullable=False),
        sa.Column("volatility_direction", sa.String(length=40), nullable=False),
        sa.Column("liquidity_direction", sa.String(length=40), nullable=False),
        sa.Column("correlation_shift", sa.String(length=80), nullable=True),
        sa.Column("heat_score", sa.Float(), nullable=True),
        sa.Column("primary_drivers", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["branch_id"], ["scenario.scenario_branches.id"], ondelete="CASCADE", name=op.f("fk_market_impacts_branch_id_scenario_branches")),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_market_impacts_event_id_events")),
        sa.ForeignKeyConstraint(["event_version_id"], ["event_core.event_versions.id"], ondelete="CASCADE", name=op.f("fk_market_impacts_event_version_id_event_versions")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_market_impacts")),
        sa.UniqueConstraint("event_version_id", "branch_id", "asset_class", "asset_key", "horizon", name="uq_market_impacts_version_branch_asset_horizon"),
        schema="analysis",
    )
    op.create_index(
        "idx_market_impacts_event_version",
        "market_impacts",
        ["event_id", "event_version_id"],
        unique=False,
        schema="analysis",
    )

    op.create_table(
        "advice_cards",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_version_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=True),
        sa.Column(
            "output_mode",
            sa.Enum("research", "investment_committee", "risk_control", name="output_mode", native_enum=False),
            nullable=False,
        ),
        sa.Column(
            "advice_type",
            sa.Enum("opportunity", "defense", "watch", "abstain", name="advice_type", native_enum=False),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("thesis", sa.Text(), nullable=False),
        sa.Column("time_window", sa.Enum("T1D", "T3D", "T2W", "T1M", name="horizon", native_enum=False), nullable=False),
        sa.Column("trigger_conditions", sa.JSON(), nullable=False),
        sa.Column("exit_conditions", sa.JSON(), nullable=False),
        sa.Column("invalidation_conditions", sa.JSON(), nullable=False),
        sa.Column("major_risks", sa.JSON(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column(
            "review_status",
            sa.Enum("draft", "review_required", "approved", "rejected", name="review_status", native_enum=False),
            server_default="draft",
            nullable=False,
        ),
        sa.Column("reviewed_by", sa.String(length=120), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["branch_id"], ["scenario.scenario_branches.id"], ondelete="SET NULL", name=op.f("fk_advice_cards_branch_id_scenario_branches")),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_advice_cards_event_id_events")),
        sa.ForeignKeyConstraint(["event_version_id"], ["event_core.event_versions.id"], ondelete="CASCADE", name=op.f("fk_advice_cards_event_version_id_event_versions")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_advice_cards")),
        schema="advice",
    )
    op.create_index(
        "idx_advice_event_version_mode",
        "advice_cards",
        ["event_id", "event_version_id", "output_mode"],
        unique=False,
        schema="advice",
    )
    op.create_index(
        "idx_advice_review_status_created_at",
        "advice_cards",
        ["review_status", "created_at"],
        unique=False,
        schema="advice",
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=120), nullable=False),
        sa.Column("actor_type", sa.String(length=40), nullable=False),
        sa.Column("actor_id", sa.String(length=120), nullable=True),
        sa.Column("target_type", sa.String(length=80), nullable=True),
        sa.Column("target_id", sa.String(length=120), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
        schema="audit",
    )
    op.create_index(
        "idx_audit_logs_workspace_created_at",
        "audit_logs",
        ["workspace_id", "created_at"],
        unique=False,
        schema="audit",
    )
    op.create_index("idx_audit_logs_target", "audit_logs", ["target_type", "target_id"], unique=False, schema="audit")

    op.create_table(
        "outbox_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column(
            "event_type",
            sa.Enum(
                "event.created",
                "event.version.created",
                "event.state.changed",
                "branch.updated",
                "group.reaction.created",
                "pricing.assessment.created",
                "advice.review.changed",
                "operation.progress",
                "operation.completed",
                name="outbox_event_type",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("aggregate_type", sa.String(length=80), nullable=False),
        sa.Column("aggregate_id", sa.String(length=120), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("retry_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_outbox_events")),
        schema="audit",
    )
    op.create_index(
        "idx_outbox_events_publish_cursor",
        "outbox_events",
        ["published_at", "created_at"],
        unique=False,
        schema="audit",
    )
    op.create_index(
        "idx_outbox_events_aggregate",
        "outbox_events",
        ["aggregate_type", "aggregate_id"],
        unique=False,
        schema="audit",
    )

    op.create_table(
        "event_dashboard_projection",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_title", sa.String(length=300), nullable=False),
        sa.Column(
            "event_status",
            sa.Enum("detected", "triaged", "active", "monitoring", "replay_required", "frozen", "archived", name="event_status", native_enum=False),
            nullable=False,
        ),
        sa.Column("latest_version_id", sa.Uuid(), nullable=True),
        sa.Column("latest_version_no", sa.Integer(), nullable=True),
        sa.Column("primary_branch_id", sa.Uuid(), nullable=True),
        sa.Column("primary_branch_name", sa.String(length=200), nullable=True),
        sa.Column("primary_branch_probability", sa.Float(), nullable=True),
        sa.Column("uncertainty_level", sa.Enum("low", "medium", "high", name="uncertainty_level", native_enum=False), nullable=True),
        sa.Column("baseline_summary", sa.JSON(), nullable=False),
        sa.Column("top_evidence_summary", sa.JSON(), nullable=False),
        sa.Column("latest_change_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_event_dashboard_projection_event_id_events")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_event_dashboard_projection")),
        sa.UniqueConstraint("event_id", name="uq_event_dashboard_projection_event_id"),
        schema="read_models",
    )
    op.create_index(
        "idx_event_dashboard_projection_workspace_updated_at",
        "event_dashboard_projection",
        ["workspace_id", "updated_at"],
        unique=False,
        schema="read_models",
    )

    op.create_table(
        "event_workbench_projection",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_version_id", sa.Uuid(), nullable=False),
        sa.Column("branch_tree_summary", sa.JSON(), nullable=False),
        sa.Column("group_reaction_matrix_summary", sa.JSON(), nullable=False),
        sa.Column("pricing_state_summary", sa.JSON(), nullable=False),
        sa.Column("heatmap_summary", sa.JSON(), nullable=False),
        sa.Column("advice_summary", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_event_workbench_projection_event_id_events")),
        sa.ForeignKeyConstraint(["event_version_id"], ["event_core.event_versions.id"], ondelete="CASCADE", name=op.f("fk_event_workbench_projection_event_version_id_event_versions")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_event_workbench_projection")),
        sa.UniqueConstraint("event_id", "event_version_id", name="uq_event_workbench_projection_event_version"),
        schema="read_models",
    )
    op.create_index(
        "idx_event_workbench_projection_workspace_updated_at",
        "event_workbench_projection",
        ["workspace_id", "updated_at"],
        unique=False,
        schema="read_models",
    )


def downgrade() -> None:
    op.drop_index("idx_event_workbench_projection_workspace_updated_at", table_name="event_workbench_projection", schema="read_models")
    op.drop_table("event_workbench_projection", schema="read_models")

    op.drop_index("idx_event_dashboard_projection_workspace_updated_at", table_name="event_dashboard_projection", schema="read_models")
    op.drop_table("event_dashboard_projection", schema="read_models")

    op.drop_index("idx_outbox_events_aggregate", table_name="outbox_events", schema="audit")
    op.drop_index("idx_outbox_events_publish_cursor", table_name="outbox_events", schema="audit")
    op.drop_table("outbox_events", schema="audit")

    op.drop_index("idx_audit_logs_target", table_name="audit_logs", schema="audit")
    op.drop_index("idx_audit_logs_workspace_created_at", table_name="audit_logs", schema="audit")
    op.drop_table("audit_logs", schema="audit")

    op.drop_index("idx_advice_review_status_created_at", table_name="advice_cards", schema="advice")
    op.drop_index("idx_advice_event_version_mode", table_name="advice_cards", schema="advice")
    op.drop_table("advice_cards", schema="advice")

    op.drop_index("idx_market_impacts_event_version", table_name="market_impacts", schema="analysis")
    op.drop_table("market_impacts", schema="analysis")

    op.drop_index("idx_pricing_state_assessments_event_version", table_name="pricing_state_assessments", schema="analysis")
    op.drop_table("pricing_state_assessments", schema="analysis")

    op.drop_index("idx_group_reactions_event_version", table_name="group_reactions", schema="analysis")
    op.drop_table("group_reactions", schema="analysis")

    op.drop_index("idx_group_state_snapshots_event_version", table_name="group_state_snapshots", schema="analysis")
    op.drop_table("group_state_snapshots", schema="analysis")

    op.drop_index("idx_group_templates_is_active", table_name="group_templates", schema="analysis")
    op.drop_table("group_templates", schema="analysis")

    op.drop_index("idx_baseline_snapshots_event_version", table_name="baseline_context_snapshots", schema="analysis")
    op.drop_table("baseline_context_snapshots", schema="analysis")

    op.drop_table("evidence_claim_relations", schema="evidence")

    op.drop_index("idx_evidence_claims_evidence_created_at", table_name="evidence_claims", schema="evidence")
    op.drop_index("idx_evidence_claims_event_created_at", table_name="evidence_claims", schema="evidence")
    op.drop_table("evidence_claims", schema="evidence")

    op.drop_index("idx_evidence_external_id", table_name="evidence_items", schema="evidence")
    op.drop_index("idx_evidence_content_hash", table_name="evidence_items", schema="evidence")
    op.drop_index("idx_evidence_workspace_source_published_at", table_name="evidence_items", schema="evidence")
    op.drop_table("evidence_items", schema="evidence")

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP SCHEMA IF EXISTS read_models CASCADE")
        op.execute("DROP SCHEMA IF EXISTS advice CASCADE")
        op.execute("DROP SCHEMA IF EXISTS analysis CASCADE")
        op.execute("DROP SCHEMA IF EXISTS evidence CASCADE")
