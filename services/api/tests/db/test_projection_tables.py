from __future__ import annotations

import pytest


def test_projection_contract_models_define_stable_payload_shapes() -> None:
    from app.infrastructure.db.projection_contracts import (
        EventDashboardProjectionPayload,
        EventWorkbenchProjectionPayload,
    )

    dashboard = EventDashboardProjectionPayload(
        baseline_summary={"macro_regime": "unknown"},
        top_evidence_summary=[{"title": "Statement"}],
        latest_change_summary="No material change",
    )
    workbench = EventWorkbenchProjectionPayload(
        branch_tree_summary={"root": "base"},
        group_reaction_matrix_summary=[{"group_code": "policy_regulators"}],
        pricing_state_summary={"state": "unpriced"},
        heatmap_summary=[{"asset_key": "USDJPY"}],
        advice_summary=[{"title": "Stay defensive"}],
    )

    assert dashboard.baseline_summary["macro_regime"] == "unknown"
    assert workbench.pricing_state_summary["state"] == "unpriced"


@pytest.mark.asyncio
async def test_projection_repository_supports_dashboard_and_workbench_upserts(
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
            top_evidence_summary=[{"title": "Central bank statement"}],
            latest_change_summary="Baseline refreshed",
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

    loaded_dashboard = await repository.get_dashboard_projection(event.id)
    loaded_workbench = await repository.get_workbench_projection(event.id, version.id)

    assert loaded_dashboard is not None
    assert loaded_dashboard.id == dashboard.id
    assert loaded_dashboard.baseline_summary["macro_regime"] == "policy_tightening"
    assert loaded_workbench is not None
    assert loaded_workbench.id == workbench.id
    assert loaded_workbench.pricing_state_summary["state"] == "partially_priced"


@pytest.mark.asyncio
async def test_workbench_projection_supports_empty_pricing_summary_for_missing_assessment(
    db_session,
    core_graph_factory,
) -> None:
    from app.infrastructure.db.projection_contracts import EventWorkbenchProjectionPayload
    from app.infrastructure.db.repositories.projections import ProjectionRepository

    event, version, branch = await core_graph_factory(db_session)
    repository = ProjectionRepository(db_session)

    await repository.upsert_workbench_projection(
        workspace_id=event.workspace_id,
        event_id=event.id,
        event_version_id=version.id,
        payload=EventWorkbenchProjectionPayload(
            branch_tree_summary={"id": str(branch.id), "name": branch.name},
            group_reaction_matrix_summary=[],
            pricing_state_summary={},
            heatmap_summary=[],
            advice_summary=[
                {
                    "id": "00000000-0000-0000-0000-000000000901",
                    "type": "watch",
                    "title": "Keep watching liquidity",
                    "confidence": 0.52,
                    "review_status": "draft",
                }
            ],
        ),
    )
    await db_session.commit()

    loaded_workbench = await repository.get_workbench_projection(event.id, version.id)

    assert loaded_workbench is not None
    assert loaded_workbench.pricing_state_summary == {}
    assert loaded_workbench.advice_summary == [
        {
            "id": "00000000-0000-0000-0000-000000000901",
            "type": "watch",
            "title": "Keep watching liquidity",
            "confidence": 0.52,
            "review_status": "draft",
        }
    ]
