"""core event records

Revision ID: 20260317_0001
Revises:
Create Date: 2026-03-17 00:00:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260317_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE SCHEMA IF NOT EXISTS event_core")
        op.execute("CREATE SCHEMA IF NOT EXISTS scenario")
        op.execute("CREATE SCHEMA IF NOT EXISTS audit")

    op.create_table(
        "events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("slug", sa.String(length=320), nullable=False),
        sa.Column("kind", sa.Enum("policy", "geopolitical", "composite", name="event_kind", native_enum=False), nullable=False),
        sa.Column("status", sa.Enum("detected", "triaged", "active", "monitoring", "replay_required", "frozen", "archived", name="event_status", native_enum=False), nullable=False),
        sa.Column("severity", sa.Enum("low", "medium", "high", "critical", name="event_severity", native_enum=False), nullable=False),
        sa.Column("uncertainty_level", sa.Enum("low", "medium", "high", name="uncertainty_level", native_enum=False), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("primary_region", sa.String(length=120), nullable=True),
        sa.Column("primary_asset_class", sa.String(length=120), nullable=True),
        sa.Column("latest_version_id", sa.Uuid(), nullable=True),
        sa.Column("current_primary_branch_id", sa.Uuid(), nullable=True),
        sa.Column("current_baseline_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("created_by", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_events")),
        sa.UniqueConstraint("workspace_id", "slug", name="uq_events_workspace_slug"),
        schema="event_core",
    )
    op.create_index(
        "idx_events_workspace_status_updated_at",
        "events",
        ["workspace_id", "status", "updated_at"],
        unique=False,
        schema="event_core",
    )
    op.create_index(
        "idx_events_workspace_kind_started_at",
        "events",
        ["workspace_id", "kind", "started_at"],
        unique=False,
        schema="event_core",
    )

    op.create_table(
        "event_state_transitions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("from_status", sa.Enum("detected", "triaged", "active", "monitoring", "replay_required", "frozen", "archived", name="event_status", native_enum=False), nullable=True),
        sa.Column("to_status", sa.Enum("detected", "triaged", "active", "monitoring", "replay_required", "frozen", "archived", name="event_status", native_enum=False), nullable=False),
        sa.Column("reason_code", sa.String(length=60), nullable=False),
        sa.Column("reason_text", sa.Text(), nullable=True),
        sa.Column("actor_type", sa.String(length=40), nullable=False),
        sa.Column("actor_id", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_event_state_transitions_event_id_events")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_event_state_transitions")),
        schema="event_core",
    )
    op.create_index(
        "idx_event_state_transitions_event_created_at",
        "event_state_transitions",
        ["event_id", "created_at"],
        unique=False,
        schema="event_core",
    )

    op.create_table(
        "event_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("version_no", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=40), nullable=False),
        sa.Column("based_on_version_id", sa.Uuid(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("change_summary", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_event_versions_event_id_events")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_event_versions")),
        sa.UniqueConstraint("event_id", "version_no", name="uq_event_versions_event_version_no"),
        schema="event_core",
    )
    op.create_index(
        "idx_event_versions_event_created_at_desc",
        "event_versions",
        ["event_id", "created_at"],
        unique=False,
        schema="event_core",
    )

    op.create_table(
        "scenario_branches",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("parent_branch_id", sa.Uuid(), nullable=True),
        sa.Column("branch_kind", sa.Enum("base", "escalation", "deescalation", "delayed", "secondary_shock", "tail", name="branch_kind", native_enum=False), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("branch_depth", sa.Integer(), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("trigger_conditions", sa.JSON(), nullable=False),
        sa.Column("invalidation_conditions", sa.JSON(), nullable=False),
        sa.Column("time_window", sa.JSON(), nullable=False),
        sa.Column("current_probability", sa.Float(), nullable=True),
        sa.Column("current_confidence", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["event_core.events.id"], ondelete="CASCADE", name=op.f("fk_scenario_branches_event_id_events")),
        sa.ForeignKeyConstraint(["parent_branch_id"], ["scenario.scenario_branches.id"], ondelete="SET NULL", name=op.f("fk_scenario_branches_parent_branch_id_scenario_branches")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_scenario_branches")),
        schema="scenario",
    )
    op.create_index(
        "idx_branches_event_parent",
        "scenario_branches",
        ["event_id", "parent_branch_id"],
        unique=False,
        schema="scenario",
    )
    op.create_index(
        "idx_branches_event_primary",
        "scenario_branches",
        ["event_id", "is_primary"],
        unique=False,
        schema="scenario",
    )

    op.create_table(
        "operations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=60), nullable=False),
        sa.Column("target_type", sa.String(length=40), nullable=False),
        sa.Column("target_id", sa.String(length=120), nullable=False),
        sa.Column("workflow_id", sa.String(length=200), nullable=True),
        sa.Column("status", sa.Enum("accepted", "running", "succeeded", "failed", "cancelled", name="operation_status", native_enum=False), nullable=False),
        sa.Column("stage", sa.String(length=80), nullable=True),
        sa.Column("progress", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(length=120), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("requested_by", sa.String(length=120), nullable=False),
        sa.Column("idempotency_key", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_operations")),
        sa.UniqueConstraint("idempotency_key", name="uq_operations_idempotency_key"),
        schema="audit",
    )
    op.create_index(
        "idx_operations_target",
        "operations",
        ["target_type", "target_id"],
        unique=False,
        schema="audit",
    )
    op.create_index(
        "idx_operations_status_created_at",
        "operations",
        ["status", "created_at"],
        unique=False,
        schema="audit",
    )


def downgrade() -> None:
    op.drop_index("idx_operations_status_created_at", table_name="operations", schema="audit")
    op.drop_index("idx_operations_target", table_name="operations", schema="audit")
    op.drop_table("operations", schema="audit")

    op.drop_index("idx_branches_event_primary", table_name="scenario_branches", schema="scenario")
    op.drop_index("idx_branches_event_parent", table_name="scenario_branches", schema="scenario")
    op.drop_table("scenario_branches", schema="scenario")

    op.drop_index("idx_event_versions_event_created_at_desc", table_name="event_versions", schema="event_core")
    op.drop_table("event_versions", schema="event_core")

    op.drop_index(
        "idx_event_state_transitions_event_created_at",
        table_name="event_state_transitions",
        schema="event_core",
    )
    op.drop_table("event_state_transitions", schema="event_core")

    op.drop_index("idx_events_workspace_kind_started_at", table_name="events", schema="event_core")
    op.drop_index("idx_events_workspace_status_updated_at", table_name="events", schema="event_core")
    op.drop_table("events", schema="event_core")

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP SCHEMA IF EXISTS audit CASCADE")
        op.execute("DROP SCHEMA IF EXISTS scenario CASCADE")
        op.execute("DROP SCHEMA IF EXISTS event_core CASCADE")
