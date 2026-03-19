from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.contracts import DashboardBaseline, DashboardEvidenceItem
from app.infrastructure.db.models import (
    BaselineContextSnapshot,
    Event,
    EventVersion,
    EvidenceClaim,
    EvidenceItem,
    ScenarioBranch,
)
from app.infrastructure.db.projection_contracts import EventDashboardProjectionPayload
from app.infrastructure.db.repositories.projections import ProjectionRepository


async def build_dashboard_projection_payload(
    session: AsyncSession,
    event: Event,
    version: EventVersion | None,
) -> EventDashboardProjectionPayload:
    baseline_summary: dict = {}
    if version is not None:
        baseline = (
            await session.execute(
                select(BaselineContextSnapshot)
                .where(
                    BaselineContextSnapshot.event_id == event.id,
                    BaselineContextSnapshot.event_version_id == version.id,
                )
                .order_by(BaselineContextSnapshot.snapshot_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if baseline is not None:
            baseline_summary = DashboardBaseline(
                macro_regime=baseline.macro_regime,
                expectation_gap=baseline.expectation_gap,
                crowding_score=baseline.crowding_score,
                liquidity_score=baseline.liquidity_score,
                pricing_state_hint=baseline.pricing_state_hint,
            ).model_dump(mode="json", exclude_none=True)

    evidence_rows = (
        await session.execute(
            select(EvidenceItem)
            .join(EvidenceClaim, EvidenceClaim.evidence_id == EvidenceItem.id)
            .where(EvidenceClaim.event_id == event.id)
            .order_by(EvidenceClaim.created_at.desc())
            .limit(5)
        )
    ).scalars()
    top_evidence_summary = [
        DashboardEvidenceItem(
            id=item.id,
            source_type=item.source_type,
            title=item.title,
            published_at=item.published_at,
            credibility_score=item.credibility_score,
        ).model_dump(mode="json", exclude_none=True)
        for item in evidence_rows
    ]

    return EventDashboardProjectionPayload(
        baseline_summary=baseline_summary,
        top_evidence_summary=top_evidence_summary,
        latest_change_summary=version.change_summary if version is not None else None,
    )


async def refresh_dashboard_projection(
    session: AsyncSession,
    event_id,
):
    resolved_event_id = UUID(str(event_id))
    event = await session.get(Event, resolved_event_id)
    if event is None:
        return None

    version = await session.get(EventVersion, event.latest_version_id) if event.latest_version_id is not None else None
    primary_branch = (
        await session.get(ScenarioBranch, event.current_primary_branch_id)
        if event.current_primary_branch_id is not None
        else None
    )

    payload = await build_dashboard_projection_payload(session, event, version)
    repository = ProjectionRepository(session)
    return await repository.upsert_dashboard_projection(
        workspace_id=event.workspace_id,
        event_id=event.id,
        event_title=event.title,
        event_status=event.status,
        latest_version_id=version.id if version is not None else None,
        latest_version_no=version.version_no if version is not None else None,
        primary_branch_id=primary_branch.id if primary_branch is not None else None,
        primary_branch_name=primary_branch.name if primary_branch is not None else None,
        primary_branch_probability=primary_branch.current_probability if primary_branch is not None else None,
        uncertainty_level=event.uncertainty_level,
        payload=payload,
    )
