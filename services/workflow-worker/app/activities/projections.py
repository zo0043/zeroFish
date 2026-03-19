from __future__ import annotations

from uuid import UUID

from sqlalchemy import select

from app.activities.contracts import ProjectionRefreshInput, ProjectionRefreshResult
from app.infrastructure.db.models import (
    AdviceCardRecord,
    BaselineContextSnapshotRecord,
    EvidenceClaimRecord,
    EvidenceItemRecord,
    EventDashboardProjectionRecord,
    EventRecord,
    EventVersionRecord,
    EventWorkbenchProjectionRecord,
    GroupReactionRecord,
    MarketImpactRecord,
    PricingStateAssessmentRecord,
    ScenarioBranchRecord,
)
from app.infrastructure.db.session import get_session_factory


def _coerce_projection_payload(
    payload: ProjectionRefreshInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    event_version_id: str | None = None,
) -> ProjectionRefreshInput:
    if isinstance(payload, ProjectionRefreshInput):
        return payload
    if isinstance(payload, dict):
        return ProjectionRefreshInput.model_validate(payload)
    return ProjectionRefreshInput(
        event_id=event_id,
        event_version_id=event_version_id,
    )


async def refresh_dashboard_projection(
    payload: ProjectionRefreshInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    event_version_id: str | None = None,
) -> ProjectionRefreshResult:
    resolved = _coerce_projection_payload(
        payload,
        event_id=event_id,
        event_version_id=event_version_id,
    )
    session_factory = get_session_factory()
    if session_factory is not None:
        resolved_event_id = UUID(resolved.event_id)
        resolved_version_id = UUID(resolved.event_version_id) if resolved.event_version_id is not None else None
        async with session_factory() as session:
            event_record = await session.get(EventRecord, resolved_event_id)
            if event_record is not None:
                version_record = (
                    await session.get(EventVersionRecord, resolved_version_id)
                    if resolved_version_id is not None
                    else (
                        await session.get(EventVersionRecord, event_record.latest_version_id)
                        if event_record.latest_version_id is not None
                        else None
                    )
                )
                baseline_record = (
                    (
                        await session.execute(
                            select(BaselineContextSnapshotRecord)
                            .where(
                                BaselineContextSnapshotRecord.event_id == resolved_event_id,
                                BaselineContextSnapshotRecord.event_version_id == version_record.id,
                            )
                            .order_by(BaselineContextSnapshotRecord.snapshot_at.desc())
                            .limit(1)
                        )
                    ).scalar_one_or_none()
                    if version_record is not None
                    else None
                )
                evidence_rows = list(
                    (
                        await session.execute(
                            select(EvidenceItemRecord)
                            .join(EvidenceClaimRecord, EvidenceClaimRecord.evidence_id == EvidenceItemRecord.id)
                            .where(EvidenceClaimRecord.event_id == resolved_event_id)
                            .order_by(EvidenceClaimRecord.created_at.desc())
                            .limit(5)
                        )
                    ).scalars()
                )
                branch_record = (
                    await session.get(ScenarioBranchRecord, event_record.current_primary_branch_id)
                    if event_record.current_primary_branch_id is not None
                    else None
                )
                projection = (
                    await session.execute(
                        select(EventDashboardProjectionRecord).where(
                            EventDashboardProjectionRecord.event_id == resolved_event_id
                        )
                    )
                ).scalar_one_or_none()
                if projection is None:
                    projection = EventDashboardProjectionRecord(
                        workspace_id=event_record.workspace_id,
                        event_id=event_record.id,
                        event_title=event_record.title,
                        event_status=event_record.status,
                        latest_version_id=version_record.id if version_record is not None else event_record.latest_version_id,
                        latest_version_no=version_record.version_no if version_record is not None else None,
                        primary_branch_id=branch_record.id if branch_record is not None else event_record.current_primary_branch_id,
                        primary_branch_name=branch_record.name if branch_record is not None else None,
                        primary_branch_probability=branch_record.current_probability if branch_record is not None else None,
                        uncertainty_level=event_record.uncertainty_level,
                        baseline_summary=_build_baseline_summary(baseline_record),
                        top_evidence_summary=_build_top_evidence_summary(evidence_rows),
                        latest_change_summary=version_record.change_summary if version_record is not None else None,
                    )
                    session.add(projection)
                else:
                    projection.workspace_id = event_record.workspace_id
                    projection.event_title = event_record.title
                    projection.event_status = event_record.status
                    projection.latest_version_id = (
                        version_record.id if version_record is not None else event_record.latest_version_id
                    )
                    projection.latest_version_no = version_record.version_no if version_record is not None else None
                    projection.primary_branch_id = (
                        branch_record.id if branch_record is not None else event_record.current_primary_branch_id
                    )
                    projection.primary_branch_name = branch_record.name if branch_record is not None else None
                    projection.primary_branch_probability = (
                        branch_record.current_probability if branch_record is not None else None
                    )
                    projection.uncertainty_level = event_record.uncertainty_level
                    projection.baseline_summary = _build_baseline_summary(baseline_record)
                    projection.top_evidence_summary = _build_top_evidence_summary(evidence_rows)
                    projection.latest_change_summary = version_record.change_summary if version_record is not None else None
                await session.commit()
    return ProjectionRefreshResult(
        event_id=resolved.event_id,
        event_version_id=resolved.event_version_id,
        dashboard_refreshed=True,
        workbench_refreshed=False,
    )


async def refresh_workbench_projection(
    payload: ProjectionRefreshInput | dict[str, object] | None = None,
    *,
    event_id: str | None = None,
    event_version_id: str | None = None,
) -> ProjectionRefreshResult:
    resolved = _coerce_projection_payload(
        payload,
        event_id=event_id,
        event_version_id=event_version_id,
    )
    session_factory = get_session_factory()
    if session_factory is not None and resolved.event_version_id is not None:
        resolved_event_id = UUID(resolved.event_id)
        resolved_version_id = UUID(resolved.event_version_id)
        async with session_factory() as session:
            event_record = await session.get(EventRecord, resolved_event_id)
            version_record = await session.get(EventVersionRecord, resolved_version_id)
            if event_record is not None and version_record is not None:
                branches = list(
                    (
                        await session.execute(
                            select(ScenarioBranchRecord)
                            .where(ScenarioBranchRecord.event_id == resolved_event_id)
                            .order_by(ScenarioBranchRecord.branch_depth.asc(), ScenarioBranchRecord.name.asc())
                        )
                    ).scalars()
                )
                branch_tree_summary = _build_branch_tree_summary(branches)
                branch_record = next(
                    (branch for branch in branches if branch.id == event_record.current_primary_branch_id),
                    branches[0] if branches else None,
                )
                group_reaction_matrix_summary = []
                pricing_state_summary: dict[str, object] = {"state": "unpriced"}
                heatmap_summary = []
                advice_summary = []
                if branch_record is not None:
                    reactions = list(
                        (
                            await session.execute(
                                select(GroupReactionRecord)
                                .where(
                                    GroupReactionRecord.event_id == resolved_event_id,
                                    GroupReactionRecord.event_version_id == resolved_version_id,
                                    GroupReactionRecord.branch_id == branch_record.id,
                                )
                                .order_by(GroupReactionRecord.created_at.asc(), GroupReactionRecord.group_code.asc())
                            )
                        ).scalars()
                    )
                    group_reaction_matrix_summary = _build_group_reaction_matrix_summary(reactions)

                    pricing = (
                        await session.execute(
                            select(PricingStateAssessmentRecord)
                            .where(
                                PricingStateAssessmentRecord.event_id == resolved_event_id,
                                PricingStateAssessmentRecord.event_version_id == resolved_version_id,
                                PricingStateAssessmentRecord.branch_id == branch_record.id,
                            )
                            .order_by(PricingStateAssessmentRecord.created_at.desc())
                            .limit(1)
                        )
                    ).scalar_one_or_none()
                    pricing_state_summary = _build_pricing_state_summary(pricing)

                    heatmap_summary = [
                        {
                            "asset_key": item.asset_key,
                            "horizon": item.horizon,
                            "heat_score": item.heat_score,
                            "price_direction": item.price_direction,
                        }
                        for item in (
                            await session.execute(
                                select(MarketImpactRecord)
                                .where(
                                    MarketImpactRecord.event_id == resolved_event_id,
                                    MarketImpactRecord.event_version_id == resolved_version_id,
                                    MarketImpactRecord.branch_id == branch_record.id,
                                )
                                .order_by(MarketImpactRecord.heat_score.desc(), MarketImpactRecord.created_at.asc())
                            )
                        ).scalars()
                    ]

                    advice_summary = [
                        {
                            "id": str(item.id),
                            "type": item.advice_type,
                            "title": item.title,
                            "confidence": item.confidence,
                            "review_status": item.review_status,
                        }
                        for item in (
                            await session.execute(
                                select(AdviceCardRecord)
                                .where(
                                    AdviceCardRecord.event_id == resolved_event_id,
                                    AdviceCardRecord.event_version_id == resolved_version_id,
                                )
                                .order_by(AdviceCardRecord.created_at.asc(), AdviceCardRecord.title.asc())
                            )
                        ).scalars()
                    ]
                projection = (
                    await session.execute(
                        select(EventWorkbenchProjectionRecord).where(
                            EventWorkbenchProjectionRecord.event_id == resolved_event_id,
                            EventWorkbenchProjectionRecord.event_version_id == resolved_version_id,
                        )
                    )
                ).scalar_one_or_none()
                if projection is None:
                    projection = EventWorkbenchProjectionRecord(
                        workspace_id=event_record.workspace_id,
                        event_id=event_record.id,
                        event_version_id=version_record.id,
                        branch_tree_summary=branch_tree_summary,
                        group_reaction_matrix_summary=group_reaction_matrix_summary,
                        pricing_state_summary=pricing_state_summary,
                        heatmap_summary=heatmap_summary,
                        advice_summary=advice_summary,
                    )
                    session.add(projection)
                else:
                    projection.workspace_id = event_record.workspace_id
                    projection.branch_tree_summary = branch_tree_summary
                    projection.group_reaction_matrix_summary = group_reaction_matrix_summary
                    projection.pricing_state_summary = pricing_state_summary
                    projection.heatmap_summary = heatmap_summary
                    projection.advice_summary = advice_summary
                await session.commit()
    return ProjectionRefreshResult(
        event_id=resolved.event_id,
        event_version_id=resolved.event_version_id,
        dashboard_refreshed=False,
        workbench_refreshed=True,
    )


def _build_baseline_summary(baseline_record: BaselineContextSnapshotRecord | None) -> dict[str, object]:
    if baseline_record is None:
        return {}
    summary: dict[str, object] = {
        "macro_regime": baseline_record.macro_regime,
        "pricing_state_hint": baseline_record.pricing_state_hint,
    }
    if baseline_record.expectation_gap is not None:
        summary["expectation_gap"] = baseline_record.expectation_gap
    if baseline_record.crowding_score is not None:
        summary["crowding_score"] = baseline_record.crowding_score
    if baseline_record.liquidity_score is not None:
        summary["liquidity_score"] = baseline_record.liquidity_score
    if baseline_record.valuation_score is not None:
        summary["valuation_score"] = baseline_record.valuation_score
    return summary


def _build_top_evidence_summary(evidence_rows: list[EvidenceItemRecord]) -> list[dict[str, object]]:
    items: list[dict[str, object]] = []
    for item in evidence_rows:
        payload: dict[str, object] = {
            "id": str(item.id),
            "source_type": item.source_type,
            "credibility_score": item.credibility_score,
        }
        if item.title is not None:
            payload["title"] = item.title
        if item.published_at is not None:
            payload["published_at"] = item.published_at.isoformat()
        items.append(payload)
    return items


def _build_branch_tree_summary(branches: list[ScenarioBranchRecord]) -> dict[str, object]:
    if not branches:
        return {}

    children_map: dict[UUID, list[ScenarioBranchRecord]] = {branch.id: [] for branch in branches}
    root = None
    for branch in branches:
        if branch.parent_branch_id and branch.parent_branch_id in children_map:
            children_map[branch.parent_branch_id].append(branch)
        elif root is None or branch.is_primary:
            root = branch
    if root is None:
        return {}

    def build(node: ScenarioBranchRecord) -> dict[str, object]:
        return {
            "id": str(node.id),
            "name": node.name,
            "branch_kind": node.branch_kind,
            "branch_depth": node.branch_depth,
            "is_primary": bool(node.is_primary),
            "is_active": bool(node.is_active),
            "probability": node.current_probability,
            "confidence": node.current_confidence,
            "children": [
                build(child)
                for child in sorted(children_map.get(node.id, []), key=lambda item: (item.branch_depth, item.name))
            ],
        }

    return build(root)


def _build_group_reaction_matrix_summary(reactions: list[GroupReactionRecord]) -> list[dict[str, object | None]]:
    matrix_by_group: dict[str, dict[str, object | None]] = {}
    for reaction in reactions:
        row = matrix_by_group.setdefault(
            reaction.group_code,
            {
                "group_code": reaction.group_code,
                "group_state": reaction.group_state,
                "T1D": None,
                "T3D": None,
                "T2W": None,
                "T1M": None,
            },
        )
        if row["group_state"] is None and reaction.group_state is not None:
            row["group_state"] = reaction.group_state
        if reaction.reaction_window in {"T1D", "T3D", "T2W", "T1M"}:
            row[reaction.reaction_window] = reaction.stance
    return list(matrix_by_group.values())


def _build_pricing_state_summary(pricing: PricingStateAssessmentRecord | None) -> dict[str, object]:
    if pricing is None:
        return {"state": "unpriced"}
    summary: dict[str, object] = {"state": pricing.state}
    if pricing.squeeze_risk_score is not None:
        summary["squeeze_risk_score"] = pricing.squeeze_risk_score
    if pricing.liquidity_fragility_score is not None:
        summary["liquidity_fragility_score"] = pricing.liquidity_fragility_score
    return summary
