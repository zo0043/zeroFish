from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest


@pytest.mark.asyncio
async def test_outbox_lists_only_unpublished_messages(db_session) -> None:
    from app.domain.enums import OutboxEventType
    from app.infrastructure.db.models import OutboxEvent
    from app.infrastructure.db.outbox_contracts import EventCreatedPayload
    from app.infrastructure.db.repositories.outbox import OutboxRepository

    repository = OutboxRepository(db_session)
    pending_message = await repository.enqueue(
        workspace_id=uuid4(),
        event_type=OutboxEventType.EVENT_CREATED,
        aggregate_type="event",
        aggregate_id="evt-pending",
        payload=EventCreatedPayload(
            event_id=uuid4(),
            event_slug="pending-event",
            triggered_by="tester",
        ),
    )
    published_message = OutboxEvent(
        workspace_id=uuid4(),
        event_type=OutboxEventType.EVENT_CREATED,
        aggregate_type="event",
        aggregate_id="evt-published",
        payload={
            "event_id": str(uuid4()),
            "event_slug": "published-event",
            "triggered_by": "tester",
        },
        published_at=datetime.now(timezone.utc),
    )
    db_session.add(published_message)
    await db_session.commit()

    pending = await repository.list_pending(limit=10)

    assert [row.id for row in pending] == [pending_message.id]


@pytest.mark.asyncio
async def test_projection_tables_support_round_trip_reads_and_timestamp_refresh(
    db_session,
    core_graph_factory,
) -> None:
    from app.domain.enums import EventStatus, UncertaintyLevel
    from app.infrastructure.db.projection_contracts import (
        EventDashboardProjectionPayload,
        EventWorkbenchProjectionPayload,
    )
    from app.infrastructure.db.repositories.projections import ProjectionRepository

    event, version, branch = await core_graph_factory(db_session)
    repository = ProjectionRepository(db_session)

    dashboard = await repository.upsert_dashboard_projection(
        workspace_id=event.workspace_id,
        event_id=event.id,
        event_title=event.title,
        event_status=EventStatus.ACTIVE,
        latest_version_id=version.id,
        latest_version_no=version.version_no,
        primary_branch_id=branch.id,
        primary_branch_name=branch.name,
        primary_branch_probability=branch.current_probability,
        uncertainty_level=UncertaintyLevel.HIGH,
        payload=EventDashboardProjectionPayload(
            baseline_summary={"macro_regime": "policy_tightening"},
            top_evidence_summary=[{"title": "Initial statement"}],
            latest_change_summary="Projection seeded",
        ),
    )
    workbench = await repository.upsert_workbench_projection(
        workspace_id=event.workspace_id,
        event_id=event.id,
        event_version_id=version.id,
        payload=EventWorkbenchProjectionPayload(
            branch_tree_summary={"root": branch.name},
            group_reaction_matrix_summary=[{"group_code": "policy_regulators", "T1D": "steady"}],
            pricing_state_summary={"state": "partially_priced"},
            heatmap_summary=[{"asset_key": "US10Y", "heat_score": 0.72}],
            advice_summary=[{"title": "Reduce duration risk"}],
        ),
    )
    await db_session.commit()
    await db_session.refresh(dashboard)
    await db_session.refresh(workbench)

    original_dashboard_updated_at = dashboard.updated_at
    original_workbench_updated_at = workbench.updated_at

    dashboard = await repository.upsert_dashboard_projection(
        workspace_id=event.workspace_id,
        event_id=event.id,
        event_title=event.title,
        event_status=EventStatus.ACTIVE,
        latest_version_id=version.id,
        latest_version_no=version.version_no,
        primary_branch_id=branch.id,
        primary_branch_name=branch.name,
        primary_branch_probability=branch.current_probability,
        uncertainty_level=UncertaintyLevel.HIGH,
        payload=EventDashboardProjectionPayload(
            baseline_summary={"macro_regime": "policy_pause"},
            top_evidence_summary=[{"title": "Updated statement"}],
            latest_change_summary="Dashboard refreshed",
        ),
    )
    workbench = await repository.upsert_workbench_projection(
        workspace_id=event.workspace_id,
        event_id=event.id,
        event_version_id=version.id,
        payload=EventWorkbenchProjectionPayload(
            branch_tree_summary={"root": branch.name},
            group_reaction_matrix_summary=[{"group_code": "policy_regulators", "T1D": "fade"}],
            pricing_state_summary={"state": "fully_priced"},
            heatmap_summary=[{"asset_key": "US10Y", "heat_score": 0.81}],
            advice_summary=[{"title": "Stay nimble"}],
        ),
    )
    await db_session.commit()
    await db_session.refresh(dashboard)
    await db_session.refresh(workbench)

    loaded_dashboard = await repository.get_dashboard_projection(event.id)
    loaded_workbench = await repository.get_workbench_projection(event.id, version.id)

    assert loaded_dashboard is not None
    assert loaded_dashboard.baseline_summary["macro_regime"] == "policy_pause"
    assert loaded_dashboard.updated_at > original_dashboard_updated_at
    assert loaded_workbench is not None
    assert loaded_workbench.pricing_state_summary["state"] == "fully_priced"
    assert loaded_workbench.updated_at > original_workbench_updated_at
