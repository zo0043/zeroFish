from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Iterable
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import PaginationParams, Principal
from app.contracts import (
    AcceptedOperationResponse,
    AdviceCard as AdviceCardResponse,
    AdviceListResponse,
    AdviceSummaryItem,
    ApproveAdviceRequest,
    AuditLogEntry,
    AuditLogListResponse,
    AttachEvidenceRequest,
    BranchListResponse,
    BranchTreeNode,
    CreateBranchRequest,
    CreateEventRequest,
    CreateExperimentRequest,
    DashboardBaseline,
    DashboardEvidenceItem,
    DashboardPrimaryBranch,
    EventDashboardResponse,
    EventExperimentCompareResponse,
    EventListItem,
    EventListResponse,
    EventResource,
    EventVersion,
    EventVersionListResponse,
    EventWorkbenchResponse,
    ExperimentCompareSide,
    ExperimentCompareStatus,
    GroupReaction as GroupReactionResponse,
    GroupMatrixRow,
    GroupReactionListResponse,
    HeatmapItem,
    MarketImpact as MarketImpactResponse,
    MarketImpactListResponse,
    NarrativeClusterListResponse,
    NarrativeClusterResponse,
    PaginationMeta,
    PortfolioEventImpactItem,
    PortfolioEventImpactResponse,
    PricingStateResponse,
    RejectAdviceRequest,
    ScenarioBranch,
    TimelineEntry,
    TimelineResponse,
    UpdateBranchRequest,
    WorkbenchPricingState,
)
from app.domain.enums import (
    EvidenceClaimType,
    EvidenceSubjectType,
    EventKind,
    EventStatus,
    OperationStatus,
    OutboxEventType,
    ReviewStatus,
    Severity,
    UncertaintyLevel,
)
from app.infrastructure.db.models import (
    AdviceCard as AdviceCardORM,
    AuditLog,
    Event,
    EventStateTransition,
    EventVersion as EventVersionORM,
)
from app.infrastructure.db.models import (
    EvidenceClaim,
    EvidenceItem,
    GroupReaction as GroupReactionORM,
    MarketImpact as MarketImpactORM,
    NarrativeCluster as NarrativeClusterORM,
    Operation,
    PricingStateAssessment,
    ScenarioBranch as ScenarioBranchORM,
)
from app.infrastructure.db.outbox_contracts import (
    AdviceReviewChangedPayload,
    BranchUpdatedPayload,
    OperationCompletedPayload,
)
from app.infrastructure.db.repositories.outbox import OutboxRepository
from app.infrastructure.observability import ensure_correlation_id
from app.infrastructure.db.repositories.audit import AuditLogRepository
from app.infrastructure.db.repositories.projections import ProjectionRepository
from app.infrastructure.temporal.dispatch import WorkflowDispatcher, get_workflow_dispatcher


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "event"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _not_found(resource: str, identifier: UUID | str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"{resource} {identifier} not found",
    )


def _conflict(message: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=message)


def _projection_unavailable(resource: str, identifier: UUID | str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=f"{resource} projection unavailable for {identifier}",
    )


def _encode_offset_cursor(offset: int) -> str:
    return str(offset)


def _decode_offset_cursor(cursor: str) -> int:
    try:
        offset = int(cursor)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid pagination cursor") from exc
    if offset < 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid pagination cursor")
    return offset


def _supports_direct_workflow_cancel(workflow_id: str | None) -> bool:
    if workflow_id is None:
        return False
    return workflow_id.startswith(("event-intake:", "event-replay:", "experiment-run:"))


def _uses_shared_lifecycle_workflow(workflow_id: str | None) -> bool:
    return bool(workflow_id and workflow_id.startswith("event-lifecycle:"))


def _operation_response(operation: Operation, *, event_id: UUID | None = None) -> AcceptedOperationResponse:
    resolved_event_id = event_id
    if resolved_event_id is None and operation.target_type == "event":
        resolved_event_id = UUID(operation.target_id)
    return AcceptedOperationResponse(
        operation_id=operation.id,
        event_id=resolved_event_id,
        workflow_id=operation.workflow_id,
        status=operation.status,
    )


def _evidence_content_hash(*, source_name: str, title: str | None, source_url: str | None, content: str) -> str:
    payload = "|".join((source_name, title or "", source_url or "", content))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


async def _write_event_audit_log(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    actor_id: str,
    event_id: UUID,
    action: str,
    details: dict,
) -> AuditLog:
    return await _write_audit_log(
        session,
        workspace_id=workspace_id,
        actor_type="user",
        actor_id=actor_id,
        action=action,
        target_type="event",
        target_id=str(event_id),
        details=details,
    )


async def _write_audit_log(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    actor_type: str,
    actor_id: str | None,
    action: str,
    target_type: str | None,
    target_id: str | None,
    details: dict,
) -> AuditLog:
    details_with_correlation = dict(details)
    details_with_correlation.setdefault("correlation_id", ensure_correlation_id())
    entry = AuditLog(
        workspace_id=workspace_id,
        action=action,
        actor_type=actor_type,
        actor_id=actor_id,
        target_type=target_type,
        target_id=target_id,
        details=details_with_correlation,
    )
    session.add(entry)
    await session.flush()
    return entry


async def _find_operation_by_idempotency_key(
    session: AsyncSession,
    workspace_id: UUID,
    key: str,
) -> Operation | None:
    stmt = select(Operation).where(
        Operation.workspace_id == workspace_id,
        Operation.idempotency_key == key,
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def _next_version_no(session: AsyncSession, event_id: UUID) -> int:
    stmt = (
        select(EventVersionORM.version_no)
        .where(EventVersionORM.event_id == event_id)
        .order_by(EventVersionORM.version_no.desc())
        .limit(1)
    )
    latest = (await session.execute(stmt)).scalar_one_or_none()
    return (latest or 0) + 1


async def _ensure_unique_slug(session: AsyncSession, workspace_id: UUID, title: str) -> str:
    base = _slugify(title)
    candidate = base
    suffix = 1
    while True:
        stmt = select(Event.id).where(
            Event.workspace_id == workspace_id,
            Event.slug == candidate,
        )
        existing = (await session.execute(stmt)).scalar_one_or_none()
        if existing is None:
            return candidate
        suffix += 1
        candidate = f"{base}-{suffix}"


def _to_event_list_item(event: Event) -> EventListItem:
    return EventListItem.model_validate(event)


def _to_event_resource(event: Event) -> EventResource:
    return EventResource.model_validate(event)


def _to_event_version(version: EventVersionORM) -> EventVersion:
    return EventVersion.model_validate(version)


def _to_scenario_branch(branch: ScenarioBranchORM) -> ScenarioBranch:
    return ScenarioBranch(
        id=branch.id,
        event_id=branch.event_id,
        parent_branch_id=branch.parent_branch_id,
        branch_kind=branch.branch_kind,
        name=branch.name,
        description=branch.description,
        branch_depth=branch.branch_depth,
        is_primary=branch.is_primary,
        is_active=branch.is_active,
        trigger_conditions=branch.trigger_conditions,
        invalidation_conditions=branch.invalidation_conditions,
        time_window=branch.time_window,
        probability=branch.current_probability,
        confidence=branch.current_confidence,
        created_at=branch.created_at,
        updated_at=branch.updated_at,
    )


def _to_projected_event_list_item(event: Event, projection) -> EventListItem:
    return EventListItem(
        id=event.id,
        title=projection.event_title,
        kind=event.kind,
        status=projection.event_status,
        severity=event.severity,
        uncertainty_level=projection.uncertainty_level or event.uncertainty_level,
        primary_region=event.primary_region,
        primary_asset_class=event.primary_asset_class,
        latest_version_id=projection.latest_version_id,
        current_primary_branch_id=projection.primary_branch_id,
        updated_at=projection.updated_at,
    )


def _filter_projected_matrix(rows: list[GroupMatrixRow], horizon) -> list[GroupMatrixRow]:
    if horizon is None:
        return rows

    window = horizon.value if hasattr(horizon, "value") else str(horizon)
    filtered: list[GroupMatrixRow] = []
    for row in rows:
        filtered.append(
            GroupMatrixRow(
                group_code=row.group_code,
                group_state=row.group_state,
                T1D=row.T1D if window == "T1D" else None,
                T3D=row.T3D if window == "T3D" else None,
                T2W=row.T2W if window == "T2W" else None,
                T1M=row.T1M if window == "T1M" else None,
            )
        )
    return filtered


def _build_branch_tree(branches: Iterable[ScenarioBranchORM]) -> BranchTreeNode:
    children_map: dict[UUID, list[ScenarioBranchORM]] = {branch.id: [] for branch in branches}
    root: ScenarioBranchORM | None = None

    for branch in branches:
        if branch.parent_branch_id and branch.parent_branch_id in children_map:
            children_map[branch.parent_branch_id].append(branch)
        elif root is None or branch.is_primary:
            root = branch

    if root is None:
        raise _not_found("branch root", "unknown")

    def build(node: ScenarioBranchORM) -> BranchTreeNode:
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
            children=[build(child) for child in children],
        )

    return build(root)


async def list_events(
    session: AsyncSession,
    principal: Principal,
    pagination: PaginationParams,
    event_status: EventStatus | None,
    kind: EventKind | None,
    severity: Severity | None,
    q: str | None,
    updated_after: datetime | None,
) -> EventListResponse:
    stmt = select(Event).where(Event.workspace_id == principal.workspace_id)
    if event_status is not None:
        stmt = stmt.where(Event.status == event_status)
    if kind is not None:
        stmt = stmt.where(Event.kind == kind)
    if severity is not None:
        stmt = stmt.where(Event.severity == severity)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Event.title.ilike(like), Event.slug.ilike(like)))
    if updated_after is not None:
        stmt = stmt.where(Event.updated_at >= updated_after)

    offset = _decode_offset_cursor(pagination.cursor) if pagination.cursor is not None else 0
    stmt = stmt.order_by(Event.updated_at.desc()).offset(offset).limit(pagination.limit + 1)
    rows = list((await session.execute(stmt)).scalars().all())
    has_more = len(rows) > pagination.limit
    items = rows[: pagination.limit]
    return EventListResponse(
        items=[_to_event_list_item(item) for item in items],
        meta=PaginationMeta(
            next_cursor=_encode_offset_cursor(offset + len(items)) if has_more and items else None,
            has_more=has_more,
        ),
    )


async def create_event(
    session: AsyncSession,
    principal: Principal,
    request: CreateEventRequest,
    idempotency_key: str,
    workflow_dispatcher: WorkflowDispatcher | None = None,
) -> AcceptedOperationResponse:
    existing = await _find_operation_by_idempotency_key(session, principal.workspace_id, idempotency_key)
    if existing is not None:
        return AcceptedOperationResponse(
            operation_id=existing.id,
            event_id=UUID(existing.target_id) if existing.target_type == "event" else None,
            workflow_id=existing.workflow_id,
        )

    slug = await _ensure_unique_slug(session, principal.workspace_id, request.title)
    event = Event(
        workspace_id=principal.workspace_id,
        title=request.title,
        slug=slug,
        kind=request.kind,
        status=EventStatus.ACTIVE,
        severity=Severity.MEDIUM,
        uncertainty_level=UncertaintyLevel.HIGH,
        started_at=_now(),
        created_by=principal.user_id,
    )
    session.add(event)
    await session.flush()

    transition = EventStateTransition(
        event_id=event.id,
        from_status=None,
        to_status=EventStatus.ACTIVE,
        reason_code="initial_triage",
        reason_text="Event created and activated",
        actor_type="user",
        actor_id=principal.user_id,
    )
    session.add(transition)
    await session.flush()

    operation = Operation(
        workspace_id=principal.workspace_id,
        kind="event_create",
        target_type="event",
        target_id=str(event.id),
        status=OperationStatus.ACCEPTED,
        stage="queued",
        progress=0,
        requested_by=principal.user_id,
        idempotency_key=idempotency_key,
    )
    session.add(operation)
    await session.flush()
    dispatcher = workflow_dispatcher or get_workflow_dispatcher()
    operation.workflow_id = (
        await dispatcher.start_event_intake_workflow(
            event_id=event.id,
            operation_id=operation.id,
            workspace_id=principal.workspace_id,
            triggered_by=principal.user_id,
        )
    ).workflow_id
    await dispatcher.start_event_lifecycle_workflow(
        event_id=event.id,
        workspace_id=principal.workspace_id,
        triggered_by=principal.user_id,
    )
    await session.commit()

    return AcceptedOperationResponse(operation_id=operation.id, event_id=event.id, workflow_id=operation.workflow_id)


async def get_event(session: AsyncSession, principal: Principal, event_id: UUID) -> Event:
    stmt = select(Event).where(Event.id == event_id, Event.workspace_id == principal.workspace_id)
    event = (await session.execute(stmt)).scalar_one_or_none()
    if event is None:
        raise _not_found("event", event_id)
    return event


async def _resolve_event_version_for_event(
    session: AsyncSession,
    event: Event,
    version_id: UUID | None,
) -> EventVersionORM | None:
    resolved_version_id = version_id or event.latest_version_id
    if resolved_version_id is None:
        return None
    version = await session.get(EventVersionORM, resolved_version_id)
    if version is None or version.event_id != event.id:
        raise _not_found("event version", resolved_version_id)
    return version


async def _resolve_branch_for_event(
    session: AsyncSession,
    event: Event,
    branch_id: UUID | None,
) -> ScenarioBranchORM | None:
    resolved_branch_id = branch_id or event.current_primary_branch_id
    if resolved_branch_id is not None:
        branch = await session.get(ScenarioBranchORM, resolved_branch_id)
        if branch is None or branch.event_id != event.id:
            raise _not_found("branch", resolved_branch_id)
        return branch

    stmt = (
        select(ScenarioBranchORM)
        .where(ScenarioBranchORM.event_id == event.id)
        .order_by(ScenarioBranchORM.is_primary.desc(), ScenarioBranchORM.branch_depth.asc())
        .limit(1)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_event_resource(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
) -> EventResource:
    event = await get_event(session, principal, event_id)
    return _to_event_resource(event)


async def get_event_dashboard(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
) -> EventDashboardResponse:
    event = await get_event(session, principal, event_id)
    projection = await ProjectionRepository(session).get_dashboard_projection(event.id)
    if projection is None:
        raise _projection_unavailable("dashboard", event.id)

    return EventDashboardResponse(
        event=_to_projected_event_list_item(event, projection),
        baseline=DashboardBaseline.model_validate(projection.baseline_summary or {}),
        primary_branch=DashboardPrimaryBranch(
            id=projection.primary_branch_id,
            name=projection.primary_branch_name,
            probability=projection.primary_branch_probability,
            confidence=None,
        ),
        top_evidence=[
            DashboardEvidenceItem.model_validate(item) for item in (projection.top_evidence_summary or [])
        ],
        last_change_summary=projection.latest_change_summary,
    )


async def list_event_versions(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    pagination: PaginationParams,
) -> EventVersionListResponse:
    await get_event(session, principal, event_id)
    offset = _decode_offset_cursor(pagination.cursor) if pagination.cursor is not None else 0
    stmt = (
        select(EventVersionORM)
        .where(EventVersionORM.event_id == event_id)
        .order_by(EventVersionORM.version_no.desc())
        .offset(offset)
        .limit(pagination.limit + 1)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    has_more = len(rows) > pagination.limit
    items = rows[: pagination.limit]
    return EventVersionListResponse(
        items=[_to_event_version(item) for item in items],
        meta=PaginationMeta(
            next_cursor=_encode_offset_cursor(offset + len(items)) if has_more and items else None,
            has_more=has_more,
        ),
    )


async def list_branches(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
) -> BranchListResponse:
    await get_event(session, principal, event_id)
    stmt = (
        select(ScenarioBranchORM)
        .where(ScenarioBranchORM.event_id == event_id)
        .order_by(ScenarioBranchORM.branch_depth.asc(), ScenarioBranchORM.name.asc())
    )
    branches = list((await session.execute(stmt)).scalars().all())
    return BranchListResponse(items=[_to_scenario_branch(branch) for branch in branches])


async def list_narratives(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    version_id: UUID | None,
) -> NarrativeClusterListResponse:
    event = await get_event(session, principal, event_id)
    version = await _resolve_event_version_for_event(session, event, version_id)

    stmt = select(NarrativeClusterORM).where(NarrativeClusterORM.event_id == event.id)
    if version is not None:
        stmt = stmt.where(NarrativeClusterORM.event_version_id == version.id)
    stmt = stmt.order_by(NarrativeClusterORM.prominence_score.desc(), NarrativeClusterORM.created_at.asc())
    rows = list((await session.execute(stmt)).scalars().all())
    return NarrativeClusterListResponse(items=[NarrativeClusterResponse.model_validate(row) for row in rows])


async def get_event_workbench(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    version_id: UUID | None,
    branch_id: UUID | None = None,
    horizon=None,
) -> EventWorkbenchResponse:
    event = await get_event(session, principal, event_id)
    version = await _resolve_event_version_for_event(session, event, version_id)

    if version is None:
        raise _not_found("event version", "latest")
    selected_branch = await _resolve_branch_for_event(session, event, branch_id)
    if selected_branch is not None and event.current_primary_branch_id is not None:
        if selected_branch.id != event.current_primary_branch_id:
            raise _projection_unavailable("workbench branch", selected_branch.id)

    projection = await ProjectionRepository(session).get_workbench_projection(event.id, version.id)
    if projection is None:
        raise _projection_unavailable("workbench", f"{event.id}:{version.id}")

    group_matrix = [
        GroupMatrixRow.model_validate(item) for item in (projection.group_reaction_matrix_summary or [])
    ]
    group_matrix = _filter_projected_matrix(group_matrix, horizon)

    heatmap = [HeatmapItem.model_validate(item) for item in (projection.heatmap_summary or [])]
    if horizon is not None:
        heatmap = [item for item in heatmap if item.horizon == horizon]
    narratives = await list_narratives(session, principal, event.id, version.id)

    return EventWorkbenchResponse(
        event_id=event.id,
        version_id=version.id,
        branch_tree=BranchTreeNode.model_validate(projection.branch_tree_summary),
        group_matrix=group_matrix,
        pricing_state=(
            WorkbenchPricingState.model_validate(projection.pricing_state_summary)
            if projection.pricing_state_summary
            else None
        ),
        heatmap=heatmap,
        advice_summary=[
            AdviceSummaryItem.model_validate(item) for item in (projection.advice_summary or [])
        ],
        narratives=narratives.items,
    )


def _group_matrix_from_reactions(rows: list[GroupReactionResponse]) -> list[GroupMatrixRow]:
    matrix_by_group: dict[str, GroupMatrixRow] = {}
    for reaction in rows:
        row = matrix_by_group.setdefault(
            reaction.group_code,
            GroupMatrixRow(group_code=reaction.group_code, group_state=reaction.group_state),
        )
        if reaction.group_state is not None and row.group_state is None:
            row.group_state = reaction.group_state
        reaction_window = str(reaction.reaction_window)
        if reaction_window == "T1D":
            row.T1D = reaction.stance
        elif reaction_window == "T3D":
            row.T3D = reaction.stance
        elif reaction_window == "T2W":
            row.T2W = reaction.stance
        elif reaction_window == "T1M":
            row.T1M = reaction.stance
    return list(matrix_by_group.values())


async def _build_compare_side(
    session: AsyncSession,
    principal: Principal,
    *,
    event_id: UUID,
    version_id: UUID,
    branch_id: UUID,
) -> tuple[ExperimentCompareSide, list[str]]:
    reactions = await list_group_reactions(session, principal, event_id, version_id, branch_id, None)
    market_impacts = await list_market_impacts(session, principal, event_id, version_id, branch_id, None, None)
    advice = await list_advice(session, principal, event_id, version_id, branch_id, None, None)

    missing_sections: list[str] = []
    pricing_state: PricingStateResponse | None = None
    try:
        pricing_state = await get_pricing_state(session, principal, event_id, version_id, branch_id)
    except HTTPException as exc:
        if exc.status_code != status.HTTP_404_NOT_FOUND:
            raise
        missing_sections.append("pricing_state")

    group_matrix = _group_matrix_from_reactions(reactions.items)
    if not group_matrix:
        missing_sections.append("group_matrix")
    if not market_impacts.items:
        missing_sections.append("market_impacts")

    return (
        ExperimentCompareSide(
            group_matrix=group_matrix,
            pricing_state=pricing_state,
            market_impacts=market_impacts.items,
            advice=advice.items,
        ),
        missing_sections,
    )


async def get_event_experiment_compare(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    version_id: UUID | None,
    branch_id: UUID,
) -> EventExperimentCompareResponse:
    event = await get_event(session, principal, event_id)
    version = await _resolve_event_version_for_event(session, event, version_id)
    if version is None:
        raise _not_found("event version", "latest")

    experiment_branch = await session.get(ScenarioBranchORM, branch_id)
    if experiment_branch is None or experiment_branch.event_id != event.id:
        raise _not_found("branch", branch_id)
    if experiment_branch.parent_branch_id is None:
        raise _not_found("baseline branch", f"parent for {branch_id}")

    baseline_branch = await session.get(ScenarioBranchORM, experiment_branch.parent_branch_id)
    if baseline_branch is None or baseline_branch.event_id != event.id:
        raise _not_found("branch", experiment_branch.parent_branch_id)

    baseline_side, baseline_missing = await _build_compare_side(
        session,
        principal,
        event_id=event.id,
        version_id=version.id,
        branch_id=baseline_branch.id,
    )
    experiment_side, experiment_missing = await _build_compare_side(
        session,
        principal,
        event_id=event.id,
        version_id=version.id,
        branch_id=experiment_branch.id,
    )

    compare_ready = len(experiment_missing) == 0
    message = None if compare_ready else "Experiment branch exists, but one or more comparison sections are not ready yet."

    return EventExperimentCompareResponse(
        event_id=event.id,
        version_id=version.id,
        baseline_branch=_to_scenario_branch(baseline_branch),
        experiment_branch=_to_scenario_branch(experiment_branch),
        baseline=baseline_side,
        experiment=experiment_side,
        status=ExperimentCompareStatus(
            compare_ready=compare_ready,
            missing_sections=experiment_missing if experiment_missing else baseline_missing,
            message=message,
        ),
    )


async def get_event_timeline(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    pagination: PaginationParams,
) -> TimelineResponse:
    await get_event(session, principal, event_id)
    offset = _decode_offset_cursor(pagination.cursor) if pagination.cursor is not None else 0
    transitions_stmt = select(EventStateTransition).where(EventStateTransition.event_id == event_id)
    versions_stmt = select(EventVersionORM).where(EventVersionORM.event_id == event_id)
    transitions = list((await session.execute(transitions_stmt)).scalars().all())
    versions = list((await session.execute(versions_stmt)).scalars().all())

    entries: list[TimelineEntry] = [
        TimelineEntry(
            id=item.id,
            entry_type="state_changed",
            title=f"Status changed to {item.to_status.value}",
            summary=item.reason_text,
            actor_type=item.actor_type,
            actor_id=item.actor_id,
            created_at=item.created_at,
        )
        for item in transitions
    ] + [
        TimelineEntry(
            id=item.id,
            entry_type="version_created",
            title=f"Version {item.version_no} created",
            summary=item.change_summary,
            actor_type="user" if item.created_by else "system",
            actor_id=item.created_by,
            created_at=item.created_at,
        )
        for item in versions
    ]
    entries.sort(key=lambda item: item.created_at, reverse=True)
    sliced = entries[offset : offset + pagination.limit]
    has_more = offset + pagination.limit < len(entries)
    return TimelineResponse(
        items=sliced,
        meta=PaginationMeta(
            next_cursor=_encode_offset_cursor(offset + len(sliced)) if has_more and sliced else None,
            has_more=has_more,
        ),
    )


async def create_branch(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    request: CreateBranchRequest,
) -> AcceptedOperationResponse:
    event = await get_event(session, principal, event_id)
    parent_branch_id = request.parent_branch_id
    parent_depth = -1

    if parent_branch_id is None and event.current_primary_branch_id is not None:
        parent_branch_id = event.current_primary_branch_id

    if parent_branch_id is not None:
        parent = await session.get(ScenarioBranchORM, parent_branch_id)
        if parent is None or parent.event_id != event.id:
            raise _not_found("branch", parent_branch_id)
        parent_depth = parent.branch_depth

    if request.is_primary:
        await session.execute(
            update(ScenarioBranchORM)
            .where(ScenarioBranchORM.event_id == event.id)
            .values(is_primary=False)
        )

    branch = ScenarioBranchORM(
        event_id=event.id,
        parent_branch_id=parent_branch_id,
        branch_kind=request.branch_kind,
        name=request.name,
        description=request.description,
        branch_depth=parent_depth + 1,
        is_primary=request.is_primary,
        is_active=True,
        trigger_conditions=request.trigger_conditions,
        invalidation_conditions=request.invalidation_conditions,
        time_window=request.time_window,
        current_probability=1.0 if request.is_primary else 0.0,
        current_confidence=0.5,
    )
    session.add(branch)
    await session.flush()

    if request.is_primary:
        event.current_primary_branch_id = branch.id

    operation = Operation(
        workspace_id=principal.workspace_id,
        kind="projection_refresh",
        target_type="event",
        target_id=str(event.id),
        status=OperationStatus.SUCCEEDED,
        stage="completed",
        progress=100,
        requested_by=principal.user_id,
    )
    session.add(operation)
    branch_kind = str(branch.branch_kind)
    await _write_event_audit_log(
        session,
        workspace_id=principal.workspace_id,
        actor_id=principal.user_id,
        event_id=event.id,
        action="branch.created",
        details={
            "branch_id": str(branch.id),
            "branch_kind": branch_kind,
            "parent_branch_id": str(branch.parent_branch_id) if branch.parent_branch_id else None,
            "is_primary": branch.is_primary,
        },
    )
    outbox_repository = OutboxRepository(session)
    await outbox_repository.enqueue(
        workspace_id=principal.workspace_id,
        event_type=OutboxEventType.BRANCH_UPDATED,
        aggregate_type="branch",
        aggregate_id=str(branch.id),
        payload=BranchUpdatedPayload(
            event_id=event.id,
            branch_id=branch.id,
            branch_kind=branch_kind,
            is_primary=branch.is_primary,
            is_active=branch.is_active,
            triggered_by=principal.user_id,
            correlation_id=ensure_correlation_id(),
        ),
    )
    await session.commit()
    return AcceptedOperationResponse(operation_id=operation.id, event_id=event.id)


async def attach_evidence(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    request: AttachEvidenceRequest,
    idempotency_key: str,
    workflow_dispatcher: WorkflowDispatcher | None = None,
) -> AcceptedOperationResponse:
    existing_operation = await _find_operation_by_idempotency_key(session, principal.workspace_id, idempotency_key)
    if existing_operation is not None:
        return _operation_response(existing_operation)

    event = await get_event(session, principal, event_id)
    attached_evidence_ids: list[UUID] = []

    for evidence_id in request.evidence_ids:
        evidence_item = (
            await session.execute(
                select(EvidenceItem).where(
                    EvidenceItem.id == evidence_id,
                    EvidenceItem.workspace_id == principal.workspace_id,
                )
            )
        ).scalar_one_or_none()
        if evidence_item is None:
            raise _not_found("evidence", evidence_id)

        existing_claim = (
            await session.execute(
                select(EvidenceClaim).where(
                    EvidenceClaim.event_id == event.id,
                    EvidenceClaim.evidence_id == evidence_item.id,
                )
            )
        ).scalar_one_or_none()
        if existing_claim is None:
            session.add(
                EvidenceClaim(
                    evidence_id=evidence_item.id,
                    event_id=event.id,
                    claim_type=EvidenceClaimType.CONTEXTUAL,
                    subject_type=EvidenceSubjectType.EVENT,
                    subject_key=str(event.id),
                    claim_text=evidence_item.title or evidence_item.source_url or f"Attached evidence {evidence_item.id}",
                    confidence=evidence_item.credibility_score,
                    extracted_by="attach_evidence",
                )
            )
        attached_evidence_ids.append(evidence_item.id)

    for manual_entry in request.manual_entries:
        evidence_item = EvidenceItem(
            workspace_id=principal.workspace_id,
            source_type=manual_entry.source_type,
            source_name=manual_entry.source_name,
            external_id=manual_entry.external_id,
            source_url=manual_entry.source_url,
            title=manual_entry.title,
            content_hash=_evidence_content_hash(
                source_name=manual_entry.source_name,
                title=manual_entry.title,
                source_url=manual_entry.source_url,
                content=manual_entry.content,
            ),
            language=manual_entry.language,
            published_at=manual_entry.published_at,
            credibility_score=manual_entry.credibility_score,
            freshness_score=manual_entry.freshness_score,
            risk_flag=manual_entry.risk_flag,
        )
        session.add(evidence_item)
        await session.flush()

        session.add(
            EvidenceClaim(
                evidence_id=evidence_item.id,
                event_id=event.id,
                claim_type=manual_entry.claim_type,
                subject_type=manual_entry.subject_type,
                subject_key=manual_entry.subject_key or str(event.id),
                claim_text=manual_entry.claim_text or manual_entry.content,
                confidence=manual_entry.credibility_score,
                extracted_by="manual_entry",
            )
        )
        attached_evidence_ids.append(evidence_item.id)

    operation = Operation(
        workspace_id=principal.workspace_id,
        kind="evidence_attach",
        target_type="event",
        target_id=str(event.id),
        status=OperationStatus.ACCEPTED,
        stage="queued",
        progress=0,
        requested_by=principal.user_id,
        idempotency_key=idempotency_key,
    )
    session.add(operation)
    await session.flush()
    dispatcher = workflow_dispatcher or get_workflow_dispatcher()
    operation.workflow_id = await dispatcher.signal_event_lifecycle_add_evidence(
        event_id=event.id,
        operation_id=operation.id,
        evidence_ids=attached_evidence_ids,
        trigger_replay=request.trigger_replay,
        triggered_by=principal.user_id,
    )
    if request.trigger_replay:
        operation.workflow_id = await dispatcher.signal_event_lifecycle_request_replay(
            event_id=event.id,
            operation_id=operation.id,
            reason_code="evidence_attached",
            triggered_by=principal.user_id,
        )

    await _write_event_audit_log(
        session,
        workspace_id=principal.workspace_id,
        actor_id=principal.user_id,
        event_id=event.id,
        action="event.evidence.attached",
        details={
            "evidence_count": len(attached_evidence_ids),
            "existing_evidence_count": len(request.evidence_ids),
            "manual_entry_count": len(request.manual_entries),
            "trigger_replay": request.trigger_replay,
            "attached_evidence_ids": [str(evidence_id) for evidence_id in attached_evidence_ids],
            "operation_id": str(operation.id),
            "event_version_id": None,
        },
    )

    await session.commit()
    return _operation_response(operation)


async def create_experiment(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    request: CreateExperimentRequest,
    idempotency_key: str,
    workflow_dispatcher: WorkflowDispatcher | None = None,
) -> AcceptedOperationResponse:
    existing_operation = await _find_operation_by_idempotency_key(session, principal.workspace_id, idempotency_key)
    if existing_operation is not None:
        return _operation_response(existing_operation, event_id=event_id)

    event = await get_event(session, principal, event_id)
    await _resolve_event_version_for_event(session, event, request.base_version_id)
    parent_branch = await _resolve_branch_for_event(session, event, None)
    if parent_branch is None:
        raise _not_found("branch", "primary")

    override_probability = next(
        (
            override.probability
            for override in request.branch_probability_overrides
            if str(override.branch_id) == str(parent_branch.id)
        ),
        0.0,
    )
    experiment_payload = request.model_dump(mode="json")

    operation = Operation(
        workspace_id=principal.workspace_id,
        kind="experiment_run",
        target_type="experiment",
        target_id=str(event.id),
        status=OperationStatus.ACCEPTED,
        stage="queued",
        progress=0,
        requested_by=principal.user_id,
        idempotency_key=idempotency_key,
    )
    session.add(operation)
    await session.flush()
    dispatcher = workflow_dispatcher or get_workflow_dispatcher()
    operation.workflow_id = (
        await dispatcher.start_event_experiment_workflow(
            event_id=event.id,
            operation_id=operation.id,
            workspace_id=principal.workspace_id,
            base_version_id=request.base_version_id,
            parent_branch_id=parent_branch.id,
            name=request.name,
            branch_probability=override_probability,
            experiment_payload=experiment_payload,
            triggered_by=principal.user_id,
        )
    ).workflow_id
    await session.commit()
    return _operation_response(operation, event_id=event.id)


async def update_branch(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    branch_id: UUID,
    request: UpdateBranchRequest,
) -> ScenarioBranch:
    event = await get_event(session, principal, event_id)
    branch = await session.get(ScenarioBranchORM, branch_id)
    if branch is None or branch.event_id != event.id:
        raise _not_found("branch", branch_id)

    if request.name is not None:
        branch.name = request.name
    if request.description is not None:
        branch.description = request.description
    if request.trigger_conditions is not None:
        branch.trigger_conditions = request.trigger_conditions
    if request.invalidation_conditions is not None:
        branch.invalidation_conditions = request.invalidation_conditions
    if request.time_window is not None:
        branch.time_window = request.time_window
    if request.is_active is not None:
        branch.is_active = request.is_active
    if request.is_primary is not None:
        if request.is_primary:
            await session.execute(
                update(ScenarioBranchORM)
                .where(ScenarioBranchORM.event_id == event.id)
                .values(is_primary=False)
            )
            branch.is_primary = True
            branch.current_probability = 1.0
            event.current_primary_branch_id = branch.id
        elif branch.is_primary:
            raise _conflict("current primary branch cannot be unset without selecting another primary branch")

    branch_kind = str(branch.branch_kind)
    await _write_event_audit_log(
        session,
        workspace_id=principal.workspace_id,
        actor_id=principal.user_id,
        event_id=event.id,
        action="branch.updated",
        details={
            "branch_id": str(branch.id),
            "branch_kind": branch_kind,
            "is_primary": branch.is_primary,
            "is_active": branch.is_active,
        },
    )
    outbox_repository = OutboxRepository(session)
    await outbox_repository.enqueue(
        workspace_id=principal.workspace_id,
        event_type=OutboxEventType.BRANCH_UPDATED,
        aggregate_type="branch",
        aggregate_id=str(branch.id),
        payload=BranchUpdatedPayload(
            event_id=event.id,
            branch_id=branch.id,
            branch_kind=branch_kind,
            is_primary=branch.is_primary,
            is_active=branch.is_active,
            triggered_by=principal.user_id,
            correlation_id=ensure_correlation_id(),
        ),
    )
    await session.commit()
    await session.refresh(branch)
    return _to_scenario_branch(branch)


async def re_evaluate_event(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    reason_code: str,
    idempotency_key: str,
    workflow_dispatcher: WorkflowDispatcher | None = None,
) -> AcceptedOperationResponse:
    existing = await _find_operation_by_idempotency_key(session, principal.workspace_id, idempotency_key)
    if existing is not None:
        return AcceptedOperationResponse(
            operation_id=existing.id,
            event_id=UUID(existing.target_id) if existing.target_type == "event" else None,
            workflow_id=existing.workflow_id,
        )

    event = await get_event(session, principal, event_id)
    operation = Operation(
        workspace_id=principal.workspace_id,
        kind="event_replay",
        target_type="event",
        target_id=str(event.id),
        status=OperationStatus.ACCEPTED,
        stage="queued",
        progress=0,
        requested_by=principal.user_id,
        idempotency_key=idempotency_key,
    )
    session.add(operation)
    await session.flush()
    dispatcher = workflow_dispatcher or get_workflow_dispatcher()
    operation.workflow_id = (
        await dispatcher.start_event_replay_workflow(
            event_id=event.id,
            operation_id=operation.id,
            workspace_id=principal.workspace_id,
            reason_code=reason_code,
            triggered_by=principal.user_id,
        )
    ).workflow_id
    await session.commit()
    return AcceptedOperationResponse(operation_id=operation.id, event_id=event.id, workflow_id=operation.workflow_id)


async def change_event_status(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    new_status: EventStatus,
    reason: str | None,
    workflow_dispatcher: WorkflowDispatcher | None = None,
) -> AcceptedOperationResponse:
    event = await get_event(session, principal, event_id)
    operation_kind = "event_freeze" if new_status == EventStatus.FROZEN else "event_resume"
    operation = Operation(
        workspace_id=principal.workspace_id,
        kind=operation_kind,
        target_type="event",
        target_id=str(event.id),
        status=OperationStatus.ACCEPTED,
        stage="queued",
        progress=0,
        requested_by=principal.user_id,
    )
    session.add(operation)
    await session.flush()
    dispatcher = workflow_dispatcher or get_workflow_dispatcher()
    if new_status == EventStatus.FROZEN:
        operation.workflow_id = await dispatcher.signal_event_lifecycle_freeze(
            event_id=event.id,
            operation_id=operation.id,
            reason=reason,
            triggered_by=principal.user_id,
        )
    else:
        operation.workflow_id = await dispatcher.signal_event_lifecycle_resume(
            event_id=event.id,
            operation_id=operation.id,
            reason=reason,
            triggered_by=principal.user_id,
        )
    await session.commit()
    return AcceptedOperationResponse(operation_id=operation.id, event_id=event.id, workflow_id=operation.workflow_id)


async def get_operation(session: AsyncSession, principal: Principal, operation_id: UUID) -> Operation:
    stmt = select(Operation).where(
        Operation.id == operation_id,
        Operation.workspace_id == principal.workspace_id,
    )
    operation = (await session.execute(stmt)).scalar_one_or_none()
    if operation is None:
        raise _not_found("operation", operation_id)
    return operation


async def cancel_operation(
    session: AsyncSession,
    principal: Principal,
    operation_id: UUID,
    workflow_dispatcher: WorkflowDispatcher | None = None,
) -> AcceptedOperationResponse:
    operation = await get_operation(session, principal, operation_id)
    if operation.status in {OperationStatus.SUCCEEDED, OperationStatus.FAILED, OperationStatus.CANCELLED}:
        raise _conflict("terminal operation cannot be cancelled")
    dispatcher = workflow_dispatcher or get_workflow_dispatcher()
    workflow_id = operation.workflow_id
    if workflow_id is not None and _supports_direct_workflow_cancel(workflow_id):
        await dispatcher.cancel_workflow_execution(workflow_id)
    elif _uses_shared_lifecycle_workflow(workflow_id) and operation.target_type == "event":
        await dispatcher.signal_event_lifecycle_cancel_requested(
            event_id=UUID(operation.target_id),
            operation_id=operation.id,
            triggered_by=principal.user_id,
        )
    operation.status = OperationStatus.CANCELLED
    operation.stage = "cancelled"
    operation.progress = operation.progress or 0
    audit_details = {
        "operation_id": str(operation.id),
        "operation_kind": operation.kind,
        "target_type": operation.target_type,
        "target_id": operation.target_id,
        "status": operation.status.value,
        "workflow_id": operation.workflow_id,
    }
    await _write_audit_log(
        session,
        workspace_id=principal.workspace_id,
        actor_type="user",
        actor_id=principal.user_id,
        action="operation.cancelled",
        target_type="operation",
        target_id=str(operation.id),
        details=audit_details,
    )

    payload_event_id: UUID | None = None
    if operation.target_type == "event":
        try:
            payload_event_id = UUID(operation.target_id)
        except ValueError:
            payload_event_id = None
        if payload_event_id is not None:
            await _write_event_audit_log(
                session,
                workspace_id=principal.workspace_id,
                actor_id=principal.user_id,
                event_id=payload_event_id,
                action="operation.cancelled",
                details=audit_details,
            )

    outbox_repository = OutboxRepository(session)
    await outbox_repository.enqueue(
        workspace_id=principal.workspace_id,
        event_type=OutboxEventType.OPERATION_COMPLETED,
        aggregate_type="operation",
        aggregate_id=str(operation.id),
        payload=OperationCompletedPayload(
            operation_id=operation.id,
            status=operation.status.value,
            error_code=operation.error_code,
            event_id=payload_event_id,
            triggered_by=principal.user_id,
            correlation_id=ensure_correlation_id(),
        ),
    )
    await session.commit()
    return _operation_response(operation)


async def get_operation_response(
    session: AsyncSession,
    principal: Principal,
    operation_id: UUID,
):
    operation = await get_operation(session, principal, operation_id)
    from app.contracts import OperationResponse

    compare_context = None
    if operation.target_type == "experiment":
        try:
            branch = await session.get(ScenarioBranchORM, UUID(operation.target_id))
        except ValueError:
            branch = None

        experiment_payload = None if branch is None else (branch.trigger_conditions or {}).get("experiment")
        base_version_id = experiment_payload.get("base_version_id") if isinstance(experiment_payload, dict) else None
        if branch is not None and base_version_id is not None:
            compare_context = OperationResponse.CompareContext(
                event_id=branch.event_id,
                branch_id=branch.id,
                version_id=UUID(str(base_version_id)),
            )

    return OperationResponse(
        id=operation.id,
        workspace_id=operation.workspace_id,
        kind=operation.kind,
        target_type=operation.target_type,
        target_id=operation.target_id,
        workflow_id=operation.workflow_id,
        status=operation.status,
        stage=operation.stage,
        progress=operation.progress,
        error_code=operation.error_code,
        error_message=operation.error_message,
        compare_context=compare_context,
        requested_by=operation.requested_by,
        created_at=operation.created_at,
        updated_at=operation.updated_at,
    )


def _portfolio_hedge_gap_score(
    assessment: PricingStateAssessment | None,
    asset_class,
) -> float | None:
    if assessment is None:
        return None
    if asset_class == "rates":
        return assessment.squeeze_risk_score
    if asset_class == "fx":
        return assessment.volatility_shock_score
    if asset_class in {"equity", "credit", "regional_risk_asset"}:
        return assessment.liquidity_fragility_score
    if asset_class in {"commodity", "gold"}:
        return assessment.stop_out_risk_score
    values = [
        value
        for value in (
            assessment.squeeze_risk_score,
            assessment.volatility_shock_score,
            assessment.liquidity_fragility_score,
            assessment.stop_out_risk_score,
        )
        if value is not None
    ]
    if not values:
        return None
    return sum(values) / len(values)


def _match_portfolio_action(impact: MarketImpactORM, advice_cards: list[AdviceCardORM]) -> str | None:
    candidates = [card for card in advice_cards if card.time_window == impact.horizon]
    if not candidates:
        return None
    candidates.sort(key=lambda card: (card.review_status != ReviewStatus.APPROVED, -card.confidence, card.title))
    return candidates[0].title


async def get_portfolio_event_impacts(
    session: AsyncSession,
    principal: Principal,
    portfolio_id: UUID,
    event_id: UUID,
) -> PortfolioEventImpactResponse:
    event = await get_event(session, principal, event_id)
    version = await _resolve_event_version_for_event(session, event, None)
    branch = await _resolve_branch_for_event(session, event, None)

    if version is None or branch is None:
        return PortfolioEventImpactResponse(portfolio_id=portfolio_id, event_id=event.id, items=[])

    market_impacts = list(
        (
            await session.execute(
                select(MarketImpactORM)
                .where(
                    MarketImpactORM.event_id == event.id,
                    MarketImpactORM.event_version_id == version.id,
                    MarketImpactORM.branch_id == branch.id,
                )
                .order_by(MarketImpactORM.heat_score.desc(), MarketImpactORM.asset_class.asc(), MarketImpactORM.asset_key.asc())
            )
        ).scalars().all()
    )
    if not market_impacts:
        return PortfolioEventImpactResponse(portfolio_id=portfolio_id, event_id=event.id, items=[])

    assessment = (
        await session.execute(
            select(PricingStateAssessment)
            .where(
                PricingStateAssessment.event_id == event.id,
                PricingStateAssessment.event_version_id == version.id,
                PricingStateAssessment.branch_id == branch.id,
            )
            .order_by(PricingStateAssessment.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    advice_cards = list(
        (
            await session.execute(
                select(AdviceCardORM)
                .where(
                    AdviceCardORM.event_id == event.id,
                    AdviceCardORM.event_version_id == version.id,
                    or_(AdviceCardORM.branch_id == branch.id, AdviceCardORM.branch_id.is_(None)),
                )
            )
        ).scalars().all()
    )

    return PortfolioEventImpactResponse(
        portfolio_id=portfolio_id,
        event_id=event.id,
        items=[
            PortfolioEventImpactItem(
                risk_factor=f"{impact.asset_class.value}:{impact.asset_key}:{impact.horizon.value}",
                exposure_direction=impact.price_direction,
                exposure_score=impact.heat_score,
                hedge_gap_score=_portfolio_hedge_gap_score(assessment, impact.asset_class),
                recommended_action=_match_portfolio_action(impact, advice_cards),
            )
            for impact in market_impacts
        ],
    )


async def list_advice_empty() -> AdviceListResponse:
    return AdviceListResponse(items=[])


async def list_group_reactions_empty() -> GroupReactionListResponse:
    return GroupReactionListResponse(items=[])


async def list_market_impacts_empty() -> MarketImpactListResponse:
    return MarketImpactListResponse(items=[])


async def list_group_reactions(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    version_id: UUID | None,
    branch_id: UUID | None,
    reaction_window,
) -> GroupReactionListResponse:
    event = await get_event(session, principal, event_id)
    version = await _resolve_event_version_for_event(session, event, version_id)
    branch = await _resolve_branch_for_event(session, event, branch_id)

    stmt = select(GroupReactionORM).where(GroupReactionORM.event_id == event.id)
    if version is not None:
        stmt = stmt.where(GroupReactionORM.event_version_id == version.id)
    if branch is not None:
        stmt = stmt.where(GroupReactionORM.branch_id == branch.id)
    if reaction_window is not None:
        stmt = stmt.where(GroupReactionORM.reaction_window == reaction_window)

    stmt = stmt.order_by(GroupReactionORM.created_at.asc(), GroupReactionORM.group_code.asc())
    rows = list((await session.execute(stmt)).scalars().all())
    return GroupReactionListResponse(items=[GroupReactionResponse.model_validate(row) for row in rows])


async def get_pricing_state(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    version_id: UUID | None,
    branch_id: UUID | None,
) -> PricingStateResponse:
    event = await get_event(session, principal, event_id)
    version = await _resolve_event_version_for_event(session, event, version_id)
    branch = await _resolve_branch_for_event(session, event, branch_id)

    stmt = select(PricingStateAssessment).where(PricingStateAssessment.event_id == event.id)
    if version is not None:
        stmt = stmt.where(PricingStateAssessment.event_version_id == version.id)
    if branch is not None:
        stmt = stmt.where(PricingStateAssessment.branch_id == branch.id)

    stmt = stmt.order_by(PricingStateAssessment.created_at.desc()).limit(1)
    assessment = (await session.execute(stmt)).scalar_one_or_none()
    if assessment is None:
        raise _not_found("pricing assessment", event_id)
    return PricingStateResponse.model_validate(assessment)


async def list_market_impacts(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    version_id: UUID | None,
    branch_id: UUID | None,
    horizon,
    asset_class,
) -> MarketImpactListResponse:
    event = await get_event(session, principal, event_id)
    version = await _resolve_event_version_for_event(session, event, version_id)
    branch = await _resolve_branch_for_event(session, event, branch_id)

    stmt = select(MarketImpactORM).where(MarketImpactORM.event_id == event.id)
    if version is not None:
        stmt = stmt.where(MarketImpactORM.event_version_id == version.id)
    if branch is not None:
        stmt = stmt.where(MarketImpactORM.branch_id == branch.id)
    if horizon is not None:
        stmt = stmt.where(MarketImpactORM.horizon == horizon)
    if asset_class is not None:
        stmt = stmt.where(MarketImpactORM.asset_class == asset_class)

    stmt = stmt.order_by(MarketImpactORM.heat_score.desc(), MarketImpactORM.created_at.asc())
    rows = list((await session.execute(stmt)).scalars().all())
    return MarketImpactListResponse(items=[MarketImpactResponse.model_validate(row) for row in rows])


async def list_advice(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    version_id: UUID | None,
    branch_id: UUID | None,
    output_mode,
    review_status,
) -> AdviceListResponse:
    event = await get_event(session, principal, event_id)
    version = await _resolve_event_version_for_event(session, event, version_id)
    branch = await _resolve_branch_for_event(session, event, branch_id)

    stmt = select(AdviceCardORM).where(AdviceCardORM.event_id == event.id)
    if version is not None:
        stmt = stmt.where(AdviceCardORM.event_version_id == version.id)
    if branch is not None:
        stmt = stmt.where(or_(AdviceCardORM.branch_id == branch.id, AdviceCardORM.branch_id.is_(None)))
    if output_mode is not None:
        stmt = stmt.where(AdviceCardORM.output_mode == output_mode)
    if review_status is not None:
        stmt = stmt.where(AdviceCardORM.review_status == review_status)

    stmt = stmt.order_by(AdviceCardORM.created_at.asc(), AdviceCardORM.title.asc())
    rows = list((await session.execute(stmt)).scalars().all())
    return AdviceListResponse(items=[AdviceCardResponse.model_validate(row) for row in rows])


async def list_audit_entries(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    pagination: PaginationParams,
) -> AuditLogListResponse:
    event = await get_event(session, principal, event_id)
    offset = _decode_offset_cursor(pagination.cursor) if pagination.cursor is not None else 0
    rows = await AuditLogRepository(session).list_event_entries(
        workspace_id=principal.workspace_id,
        event_id=event.id,
        offset=offset,
        limit=pagination.limit + 1,
    )
    has_more = len(rows) > pagination.limit
    items = rows[: pagination.limit]
    return AuditLogListResponse(
        items=[
            AuditLogEntry(
                id=item.id,
                action=item.action,
                actor_type=item.actor_type,
                actor_id=item.actor_id,
                target_type=item.target_type,
                target_id=item.target_id,
                metadata=item.details,
                created_at=item.created_at,
            )
            for item in items
        ],
        meta=PaginationMeta(
            next_cursor=_encode_offset_cursor(offset + len(items)) if has_more and items else None,
            has_more=has_more,
        ),
    )


async def _get_advice_card(
    session: AsyncSession,
    principal: Principal,
    advice_id: UUID,
) -> AdviceCardORM:
    stmt = (
        select(AdviceCardORM)
        .join(Event, AdviceCardORM.event_id == Event.id)
        .where(
            AdviceCardORM.id == advice_id,
            Event.workspace_id == principal.workspace_id,
        )
    )
    advice = (await session.execute(stmt)).scalar_one_or_none()
    if advice is None:
        raise _not_found("advice", advice_id)
    return advice


async def _change_advice_review_status(
    session: AsyncSession,
    principal: Principal,
    advice_id: UUID,
    new_status: ReviewStatus,
    *,
    output_mode=None,
    reason: str | None = None,
    comment: str | None = None,
) -> AdviceCardResponse:
    advice = await _get_advice_card(session, principal, advice_id)
    if output_mode is not None and advice.output_mode != output_mode:
        raise _conflict("advice output mode does not match requested approval scope")

    advice.review_status = new_status
    advice.reviewed_by = principal.user_id
    advice.reviewed_at = _now()
    await session.flush()

    await _write_event_audit_log(
        session,
        workspace_id=principal.workspace_id,
        actor_id=principal.user_id,
        event_id=advice.event_id,
        action="advice.review.changed",
        details={
            "advice_card_id": str(advice.id),
            "review_status": advice.review_status.value,
            "reason": reason,
            "comment": comment,
        },
    )

    outbox_repository = OutboxRepository(session)
    await outbox_repository.enqueue(
        workspace_id=principal.workspace_id,
        event_type=OutboxEventType.ADVICE_REVIEW_CHANGED,
        aggregate_type="advice_card",
        aggregate_id=str(advice.id),
        payload=AdviceReviewChangedPayload(
            event_id=advice.event_id,
            event_version_id=advice.event_version_id,
            advice_card_id=advice.id,
            review_status=advice.review_status.value,
            reason=reason,
            comment=comment,
            triggered_by=principal.user_id,
            correlation_id=ensure_correlation_id(),
        ),
    )

    await session.commit()
    await session.refresh(advice)
    return AdviceCardResponse.model_validate(advice)


async def approve_advice(
    session: AsyncSession,
    principal: Principal,
    advice_id: UUID,
    request: ApproveAdviceRequest,
) -> AdviceCardResponse:
    return await _change_advice_review_status(
        session,
        principal,
        advice_id,
        ReviewStatus.APPROVED,
        output_mode=request.output_mode,
        comment=request.comment,
    )


async def reject_advice(
    session: AsyncSession,
    principal: Principal,
    advice_id: UUID,
    request: RejectAdviceRequest,
) -> AdviceCardResponse:
    return await _change_advice_review_status(
        session,
        principal,
        advice_id,
        ReviewStatus.REJECTED,
        reason=request.reason,
        comment=request.comment,
    )
