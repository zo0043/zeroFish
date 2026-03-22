from __future__ import annotations

from collections.abc import Iterable
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.contracts import AdviceSummaryItem, BranchTreeNode, GroupMatrixRow, HeatmapItem, WorkbenchPricingState
from app.infrastructure.db.models import (
    AdviceCard,
    Event,
    EventVersion,
    GroupReaction,
    MarketImpact,
    PricingStateAssessment,
    ScenarioBranch,
)
from app.infrastructure.db.projection_contracts import EventWorkbenchProjectionPayload
from app.infrastructure.db.repositories.projections import ProjectionRepository


def _enum_value(value) -> str:
    return value.value if hasattr(value, "value") else str(value)


def _build_branch_tree(branches: Iterable[ScenarioBranch]) -> BranchTreeNode:
    children_map = {branch.id: [] for branch in branches}
    root = None

    for branch in branches:
        if branch.parent_branch_id and branch.parent_branch_id in children_map:
            children_map[branch.parent_branch_id].append(branch)
        elif root is None or branch.is_primary:
            root = branch

    if root is None:
        raise ValueError("branch root not found")

    def resolve_compare_context(node: ScenarioBranch) -> BranchTreeNode.CompareContext | None:
        experiment = node.trigger_conditions.get("experiment") if isinstance(node.trigger_conditions, dict) else None
        if not isinstance(experiment, dict):
            return None
        base_version_id = experiment.get("base_version_id")
        if base_version_id is None:
            return None
        return BranchTreeNode.CompareContext(branch_id=node.id, version_id=UUID(str(base_version_id)))

    def build(node: ScenarioBranch) -> BranchTreeNode:
        children = sorted(children_map.get(node.id, []), key=lambda item: (item.branch_depth, item.name))
        return BranchTreeNode(
            id=node.id,
            name=node.name,
            branch_kind=node.branch_kind,
            branch_depth=node.branch_depth,
            is_primary=node.is_primary,
            is_active=node.is_active,
            probability=node.current_probability,
            confidence=node.current_confidence,
            compare_context=resolve_compare_context(node),
            children=[build(child) for child in children],
        )

    return build(root)


async def build_workbench_projection_payload(
    session: AsyncSession,
    event: Event,
    version: EventVersion,
) -> EventWorkbenchProjectionPayload:
    branches = list(
        (
            await session.execute(
                select(ScenarioBranch)
                .where(ScenarioBranch.event_id == event.id)
                .order_by(ScenarioBranch.branch_depth.asc(), ScenarioBranch.name.asc())
            )
        ).scalars()
    )
    if not branches:
        raise ValueError("branches are required to build workbench projection")

    branch_tree = _build_branch_tree(branches)
    selected_branch = next((branch for branch in branches if branch.id == event.current_primary_branch_id), branches[0])

    reactions = list(
        (
            await session.execute(
                select(GroupReaction)
                .where(
                    GroupReaction.event_id == event.id,
                    GroupReaction.event_version_id == version.id,
                    GroupReaction.branch_id == selected_branch.id,
                )
                .order_by(GroupReaction.created_at.asc(), GroupReaction.group_code.asc())
            )
        ).scalars()
    )
    matrix_by_group: dict[str, GroupMatrixRow] = {}
    for reaction in reactions:
        row = matrix_by_group.setdefault(
            reaction.group_code,
            GroupMatrixRow(group_code=reaction.group_code, group_state=reaction.group_state),
        )
        if reaction.group_state is not None and row.group_state is None:
            row.group_state = reaction.group_state
        reaction_window = _enum_value(reaction.reaction_window)
        if reaction_window == "T1D":
            row.T1D = reaction.stance
        elif reaction_window == "T3D":
            row.T3D = reaction.stance
        elif reaction_window == "T2W":
            row.T2W = reaction.stance
        elif reaction_window == "T1M":
            row.T1M = reaction.stance

    pricing = (
        await session.execute(
            select(PricingStateAssessment)
            .where(
                PricingStateAssessment.event_id == event.id,
                PricingStateAssessment.event_version_id == version.id,
                PricingStateAssessment.branch_id == selected_branch.id,
            )
            .order_by(PricingStateAssessment.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    pricing_state_summary = (
        WorkbenchPricingState(
            state=pricing.state,
            squeeze_risk_score=pricing.squeeze_risk_score,
            liquidity_fragility_score=pricing.liquidity_fragility_score,
        ).model_dump(mode="json", exclude_none=True)
        if pricing is not None
        else {}
    )

    heatmap_summary = [
        HeatmapItem(
            asset_key=item.asset_key,
            horizon=item.horizon,
            heat_score=item.heat_score,
            price_direction=item.price_direction,
        ).model_dump(mode="json", exclude_none=True)
        for item in (
            await session.execute(
                select(MarketImpact)
                .where(
                    MarketImpact.event_id == event.id,
                    MarketImpact.event_version_id == version.id,
                    MarketImpact.branch_id == selected_branch.id,
                )
                .order_by(MarketImpact.heat_score.desc(), MarketImpact.created_at.asc())
            )
        ).scalars()
    ]

    advice_summary = [
        AdviceSummaryItem(
            id=item.id,
            type=item.advice_type,
            title=item.title,
            confidence=item.confidence,
            review_status=item.review_status,
        ).model_dump(mode="json", exclude_none=True)
        for item in (
            await session.execute(
                select(AdviceCard)
                .where(
                    AdviceCard.event_id == event.id,
                    AdviceCard.event_version_id == version.id,
                )
                .order_by(AdviceCard.created_at.asc(), AdviceCard.title.asc())
            )
        ).scalars()
    ]

    return EventWorkbenchProjectionPayload(
        branch_tree_summary=branch_tree.model_dump(mode="json"),
        group_reaction_matrix_summary=[item.model_dump(mode="json") for item in matrix_by_group.values()],
        pricing_state_summary=pricing_state_summary,
        heatmap_summary=heatmap_summary,
        advice_summary=advice_summary,
    )


async def refresh_workbench_projection(
    session: AsyncSession,
    event_id,
    event_version_id=None,
):
    resolved_event_id = UUID(str(event_id))
    event = await session.get(Event, resolved_event_id)
    if event is None:
        return None

    resolved_version_id = UUID(str(event_version_id)) if event_version_id is not None else event.latest_version_id
    if resolved_version_id is None:
        return None

    version = await session.get(EventVersion, resolved_version_id)
    if version is None or version.event_id != event.id:
        return None

    payload = await build_workbench_projection_payload(session, event, version)
    repository = ProjectionRepository(session)
    return await repository.upsert_workbench_projection(
        workspace_id=event.workspace_id,
        event_id=event.id,
        event_version_id=version.id,
        payload=payload,
    )
