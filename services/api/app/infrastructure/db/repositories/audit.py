from __future__ import annotations

from uuid import UUID

from sqlalchemy import select

from app.infrastructure.db.models import AuditLog
from app.infrastructure.db.repositories.base import Repository


class AuditLogRepository(Repository[AuditLog]):
    model = AuditLog

    async def append_audit_log(self, entry: AuditLog) -> AuditLog:
        return await self.add(entry)

    async def append_audit_logs(self, entries: list[AuditLog]) -> list[AuditLog]:
        for entry in entries:
            self.session.add(entry)
        await self.flush()
        return entries

    async def list_audit_logs_for_event(
        self,
        *,
        workspace_id: UUID,
        event_id: UUID,
        offset: int,
        limit: int,
    ) -> list[AuditLog]:
        stmt = (
            select(AuditLog)
            .where(
                AuditLog.workspace_id == workspace_id,
                AuditLog.target_type == "event",
                AuditLog.target_id == str(event_id),
            )
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_audit_logs_for_target(
        self,
        *,
        workspace_id: UUID,
        target_type: str,
        target_id: str,
        offset: int,
        limit: int,
    ) -> list[AuditLog]:
        stmt = (
            select(AuditLog)
            .where(
                AuditLog.workspace_id == workspace_id,
                AuditLog.target_type == target_type,
                AuditLog.target_id == target_id,
            )
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list((await self.session.execute(stmt)).scalars().all())
