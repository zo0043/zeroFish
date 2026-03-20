from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import PaginationParams, Principal
from app.application.core_records import _decode_offset_cursor, _encode_offset_cursor, get_event
from app.contracts import AuditLogEntry, AuditLogListResponse, PaginationMeta
from app.infrastructure.db.repositories.audit import AuditLogRepository


async def list_event_audit_entries(
    session: AsyncSession,
    principal: Principal,
    event_id: UUID,
    pagination: PaginationParams,
) -> AuditLogListResponse:
    event = await get_event(session, principal, event_id)
    offset = _decode_offset_cursor(pagination.cursor) if pagination.cursor is not None else 0
    repository = AuditLogRepository(session)
    rows = await repository.list_audit_logs_for_event(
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
