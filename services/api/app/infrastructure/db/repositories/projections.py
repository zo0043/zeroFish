from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select

from app.domain.enums import EventStatus, UncertaintyLevel
from app.infrastructure.db.models import EventDashboardProjection, EventWorkbenchProjection
from app.infrastructure.db.projection_contracts import (
    EventDashboardProjectionPayload,
    EventWorkbenchProjectionPayload,
)
from app.infrastructure.db.repositories.base import Repository


class ProjectionRepository(Repository[EventDashboardProjection]):
    model = EventDashboardProjection

    async def upsert_dashboard_projection(
        self,
        *,
        workspace_id: UUID,
        event_id: UUID,
        event_title: str,
        event_status: EventStatus,
        latest_version_id: UUID | None,
        latest_version_no: int | None,
        primary_branch_id: UUID | None,
        primary_branch_name: str | None,
        primary_branch_probability: float | None,
        uncertainty_level: UncertaintyLevel | None,
        payload: EventDashboardProjectionPayload,
    ) -> EventDashboardProjection:
        stmt = select(EventDashboardProjection).where(EventDashboardProjection.event_id == event_id)
        projection = (await self.session.execute(stmt)).scalar_one_or_none()
        if projection is None:
            projection = EventDashboardProjection(
                workspace_id=workspace_id,
                event_id=event_id,
                event_title=event_title,
                event_status=event_status,
                latest_version_id=latest_version_id,
                latest_version_no=latest_version_no,
                primary_branch_id=primary_branch_id,
                primary_branch_name=primary_branch_name,
                primary_branch_probability=primary_branch_probability,
                uncertainty_level=uncertainty_level,
                baseline_summary=payload.baseline_summary,
                top_evidence_summary=payload.top_evidence_summary,
                latest_change_summary=payload.latest_change_summary,
            )
            await self.add(projection)
            return projection

        projection.workspace_id = workspace_id
        projection.event_title = event_title
        projection.event_status = event_status
        projection.latest_version_id = latest_version_id
        projection.latest_version_no = latest_version_no
        projection.primary_branch_id = primary_branch_id
        projection.primary_branch_name = primary_branch_name
        projection.primary_branch_probability = primary_branch_probability
        projection.uncertainty_level = uncertainty_level
        projection.baseline_summary = payload.baseline_summary
        projection.top_evidence_summary = payload.top_evidence_summary
        projection.latest_change_summary = payload.latest_change_summary
        projection.updated_at = datetime.now(timezone.utc)
        await self.flush()
        return projection

    async def upsert_workbench_projection(
        self,
        *,
        workspace_id: UUID,
        event_id: UUID,
        event_version_id: UUID,
        payload: EventWorkbenchProjectionPayload,
    ) -> EventWorkbenchProjection:
        stmt = select(EventWorkbenchProjection).where(
            EventWorkbenchProjection.event_id == event_id,
            EventWorkbenchProjection.event_version_id == event_version_id,
        )
        projection = (await self.session.execute(stmt)).scalar_one_or_none()
        if projection is None:
            projection = EventWorkbenchProjection(
                workspace_id=workspace_id,
                event_id=event_id,
                event_version_id=event_version_id,
                branch_tree_summary=payload.branch_tree_summary,
                group_reaction_matrix_summary=payload.group_reaction_matrix_summary,
                pricing_state_summary=payload.pricing_state_summary,
                heatmap_summary=payload.heatmap_summary,
                advice_summary=payload.advice_summary,
            )
            self.session.add(projection)
            await self.flush()
            return projection

        projection.workspace_id = workspace_id
        projection.branch_tree_summary = payload.branch_tree_summary
        projection.group_reaction_matrix_summary = payload.group_reaction_matrix_summary
        projection.pricing_state_summary = payload.pricing_state_summary
        projection.heatmap_summary = payload.heatmap_summary
        projection.advice_summary = payload.advice_summary
        projection.updated_at = datetime.now(timezone.utc)
        await self.flush()
        return projection

    async def get_dashboard_projection(self, event_id: UUID) -> EventDashboardProjection | None:
        stmt = select(EventDashboardProjection).where(EventDashboardProjection.event_id == event_id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_workbench_projection(
        self,
        event_id: UUID,
        event_version_id: UUID,
    ) -> EventWorkbenchProjection | None:
        stmt = select(EventWorkbenchProjection).where(
            EventWorkbenchProjection.event_id == event_id,
            EventWorkbenchProjection.event_version_id == event_version_id,
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()
