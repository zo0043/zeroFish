from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.authorization import require_event_access, require_global_permission
from app.api.dependencies import DbSessionDep, IdempotencyKeyDep, PaginationDep, PrincipalDep
from app.application.core_records import (
    attach_evidence as attach_evidence_record,
    change_event_status,
    create_event as create_event_record,
    get_event_dashboard as get_event_dashboard_record,
    get_event_resource,
    get_event_timeline as get_event_timeline_record,
    list_audit_entries,
    list_event_versions as list_event_versions_record,
    list_events as list_events_record,
    re_evaluate_event as re_evaluate_event_record,
)
from app.contracts import (
    AcceptedOperationResponse,
    AttachEvidenceRequest,
    AuditLogListResponse,
    CreateEventRequest,
    EventDashboardResponse,
    EventKind,
    EventListResponse,
    EventResource,
    EventStatus,
    EventVersionListResponse,
    FreezeEventRequest,
    ReEvaluateEventRequest,
    ResumeEventRequest,
    Severity,
    TimelineResponse,
)

router = APIRouter(prefix="/api/v1/events")


@router.get("", response_model=EventListResponse, tags=["Events"], operation_id="listEvents")
async def list_events(
    session: DbSessionDep,
    _: PrincipalDep,
    pagination: PaginationDep,
    event_status: Annotated[EventStatus | None, Query(alias="status")] = None,
    kind: EventKind | None = None,
    severity: Severity | None = None,
    q: str | None = None,
    updated_after: datetime | None = None,
) -> EventListResponse:
    await require_global_permission(session, principal=_, permission="view_event")
    return await list_events_record(session, _, pagination, event_status, kind, severity, q, updated_after)


@router.post(
    "",
    response_model=AcceptedOperationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Events"],
    operation_id="createEvent",
)
async def create_event(
    session: DbSessionDep,
    request: CreateEventRequest,
    principal: PrincipalDep,
    idempotency_key: IdempotencyKeyDep,
) -> AcceptedOperationResponse:
    await require_global_permission(session, principal=principal, permission="modify_event")
    return await create_event_record(session, principal, request, idempotency_key)


@router.get(
    "/{event_id}",
    response_model=EventResource,
    tags=["Events"],
    operation_id="getEvent",
)
async def get_event(event_id: UUID, session: DbSessionDep, principal: PrincipalDep) -> EventResource:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await get_event_resource(session, principal, event_id)


@router.get(
    "/{event_id}/dashboard",
    response_model=EventDashboardResponse,
    tags=["Dashboard"],
    operation_id="getEventDashboard",
)
async def get_event_dashboard(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
) -> EventDashboardResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await get_event_dashboard_record(session, principal, event_id)


@router.get(
    "/{event_id}/timeline",
    response_model=TimelineResponse,
    tags=["Events"],
    operation_id="getEventTimeline",
)
async def get_event_timeline(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    pagination: PaginationDep,
) -> TimelineResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await get_event_timeline_record(session, principal, event_id, pagination)


@router.get(
    "/{event_id}/versions",
    response_model=EventVersionListResponse,
    tags=["Events"],
    operation_id="listEventVersions",
)
async def list_event_versions(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    pagination: PaginationDep,
) -> EventVersionListResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="view_event")
    return await list_event_versions_record(session, principal, event_id, pagination)


@router.get(
    "/{event_id}/audit",
    response_model=AuditLogListResponse,
    tags=["Events"],
    operation_id="getEventAudit",
)
async def get_event_audit(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    pagination: PaginationDep,
) -> AuditLogListResponse:
    await require_event_access(
        session,
        principal=principal,
        event_id=event_id,
        permission="view_audit",
        audit_role_denial=True,
    )
    return await list_audit_entries(session, principal, event_id, pagination)


@router.post(
    "/{event_id}/evidence",
    response_model=AcceptedOperationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Evidence"],
    operation_id="attachEvidence",
)
async def attach_evidence(
    event_id: UUID,
    session: DbSessionDep,
    request: AttachEvidenceRequest,
    principal: PrincipalDep,
    idempotency_key: IdempotencyKeyDep,
) -> AcceptedOperationResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="modify_event")
    return await attach_evidence_record(session, principal, event_id, request, idempotency_key)


@router.post(
    "/{event_id}/re-evaluate",
    response_model=AcceptedOperationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Events"],
    operation_id="reEvaluateEvent",
)
async def re_evaluate_event(
    event_id: UUID,
    session: DbSessionDep,
    request: ReEvaluateEventRequest,
    principal: PrincipalDep,
    idempotency_key: IdempotencyKeyDep,
) -> AcceptedOperationResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="modify_event")
    return await re_evaluate_event_record(
        session,
        principal,
        event_id,
        request.reason_code,
        idempotency_key,
    )


@router.post(
    "/{event_id}/freeze",
    response_model=AcceptedOperationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Events"],
    operation_id="freezeEvent",
)
async def freeze_event(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    request: FreezeEventRequest | None = None,
) -> AcceptedOperationResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="modify_event")
    reason = request.reason if request else None
    return await change_event_status(session, principal, event_id, EventStatus.FROZEN, reason)


@router.post(
    "/{event_id}/resume",
    response_model=AcceptedOperationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Events"],
    operation_id="resumeEvent",
)
async def resume_event(
    event_id: UUID,
    session: DbSessionDep,
    principal: PrincipalDep,
    request: ResumeEventRequest | None = None,
) -> AcceptedOperationResponse:
    await require_event_access(session, principal=principal, event_id=event_id, permission="modify_event")
    reason = request.reason if request else None
    return await change_event_status(session, principal, event_id, EventStatus.ACTIVE, reason)
