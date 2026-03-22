from __future__ import annotations

from uuid import UUID

from app.infrastructure.db.models import AuditLog
from app.infrastructure.db.queries.audit import event_audit_entries_query
from app.infrastructure.db.repositories.base import Repository


class AuditLogRepository(Repository[AuditLog]):
    model = AuditLog

    async def list_event_entries(
        self,
        *,
        workspace_id: UUID,
        event_id: UUID,
        offset: int,
        limit: int,
    ) -> list[AuditLog]:
        stmt = event_audit_entries_query(workspace_id=workspace_id, event_id=event_id).offset(offset).limit(limit)
        return list((await self.session.execute(stmt)).scalars().all())
