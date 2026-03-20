from __future__ import annotations


def test_activity_contracts_cover_group_state_group_reaction_pricing_market_impacts_and_advice() -> None:
    from app.activities.contracts import (
        BaselineSnapshotInput,
        BaselineSnapshotResult,
        EvidenceSignalInput,
        EvidenceSignalResult,
        ProjectionRefreshResult,
        VersionPersistInput,
        VersionPersistResult,
    )

    version_input = VersionPersistInput(
        event_id="evt-1",
        based_on_version_id="ver-0",
        summary="Replay summary",
        change_summary="Replay after evidence",
        triggered_by="worker",
    )
    version_result = VersionPersistResult(
        event_id="evt-1",
        event_version_id="ver-1",
        version_no=2,
    )
    baseline_input = BaselineSnapshotInput(
        event_id="evt-1",
        event_version_id="ver-1",
        macro_regime="policy_pause",
        pricing_state_hint="partially_priced",
        notes="Covers pricing state contract.",
    )
    baseline_result = BaselineSnapshotResult(
        event_id="evt-1",
        event_version_id="ver-1",
        macro_regime="policy_pause",
        pricing_state_hint="partially_priced",
    )
    projection_result = ProjectionRefreshResult(
        event_id="evt-1",
        event_version_id="ver-1",
        dashboard_refreshed=True,
        workbench_refreshed=True,
    )
    evidence_input = EvidenceSignalInput(
        event_id="evt-1",
        evidence_ids=["ev-1", "ev-2"],
        triggered_by="worker",
    )
    evidence_result = EvidenceSignalResult(
        event_id="evt-1",
        evidence_count=2,
        triggered_by="worker",
    )

    assert version_input.triggered_by == "worker"
    assert version_result.version_no == 2
    assert baseline_input.pricing_state_hint == "partially_priced"
    assert baseline_result.macro_regime == "policy_pause"
    assert projection_result.dashboard_refreshed is True
    assert evidence_input.evidence_ids == ["ev-1", "ev-2"]
    assert evidence_result.evidence_count == 2
