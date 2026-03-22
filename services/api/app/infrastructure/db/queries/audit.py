from __future__ import annotations

from uuid import UUID

from sqlalchemy import Select, select

from app.infrastructure.db.models import AuditLog


def event_audit_entries_query(*, workspace_id: UUID, event_id: UUID) -> Select[tuple[AuditLog]]:
    return (
        select(AuditLog)
        .where(
            AuditLog.workspace_id == workspace_id,
            AuditLog.target_type == "event",
            AuditLog.target_id == str(event_id),
        )
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    )
