from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.auth.principal import Principal
from app.infrastructure.auth.rbac import Permission, has_permission
from app.infrastructure.auth.workspace_guard import ensure_workspace_access
from app.infrastructure.db.models import AdviceCard, AuditLog, Event, Operation
from app.infrastructure.observability import ensure_correlation_id


def _forbidden() -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")


def _not_found(target_type: str, target_id: UUID) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{target_type} '{target_id}' was not found")


async def _record_denial(
    session: AsyncSession,
    *,
    principal: Principal,
    reason: str,
    permission: Permission,
    target_type: str,
    target_id: UUID | str,
    target_workspace_id: UUID | None,
) -> None:
    session.add(
        AuditLog(
            workspace_id=principal.workspace_id,
            action="authorization.denied",
            actor_type="user",
            actor_id=principal.user_id,
            target_type=target_type,
            target_id=str(target_id),
            details={
                "reason": reason,
                "required_permission": permission,
                "target_type": target_type,
                "target_id": str(target_id),
                "actor_workspace_id": str(principal.workspace_id),
                "target_workspace_id": str(target_workspace_id) if target_workspace_id is not None else None,
                "correlation_id": ensure_correlation_id(),
            },
        )
    )
    await session.commit()


async def _ensure_permission(
    session: AsyncSession,
    *,
    principal: Principal,
    permission: Permission,
    target_type: str,
    target_id: UUID | str,
    target_workspace_id: UUID | None,
    audit_on_denial: bool,
) -> None:
    if has_permission(principal.roles, permission):
        return
    if audit_on_denial:
        await _record_denial(
            session,
            principal=principal,
            reason="missing_permission",
            permission=permission,
            target_type=target_type,
            target_id=target_id,
            target_workspace_id=target_workspace_id,
        )
    raise _forbidden()


async def require_global_permission(
    session: AsyncSession,
    *,
    principal: Principal,
    permission: Permission,
) -> None:
    await _ensure_permission(
        session,
        principal=principal,
        permission=permission,
        target_type="global",
        target_id="global",
        target_workspace_id=principal.workspace_id,
        audit_on_denial=False,
    )


async def require_event_access(
    session: AsyncSession,
    *,
    principal: Principal,
    event_id: UUID,
    permission: Permission,
    audit_role_denial: bool = False,
) -> None:
    event = await session.get(Event, event_id)
    if event is None:
        raise _not_found("event", event_id)

    try:
        ensure_workspace_access(principal=principal, workspace_id=event.workspace_id)
    except PermissionError as exc:
        await _record_denial(
            session,
            principal=principal,
            reason="cross_workspace",
            permission=permission,
            target_type="event",
            target_id=event_id,
            target_workspace_id=event.workspace_id,
        )
        raise _forbidden() from exc

    await _ensure_permission(
        session,
        principal=principal,
        permission=permission,
        target_type="event",
        target_id=event_id,
        target_workspace_id=event.workspace_id,
        audit_on_denial=audit_role_denial,
    )


async def require_operation_access(
    session: AsyncSession,
    *,
    principal: Principal,
    operation_id: UUID,
    permission: Permission,
) -> None:
    operation = await session.get(Operation, operation_id)
    if operation is None:
        raise _not_found("operation", operation_id)

    try:
        ensure_workspace_access(principal=principal, workspace_id=operation.workspace_id)
    except PermissionError as exc:
        await _record_denial(
            session,
            principal=principal,
            reason="cross_workspace",
            permission=permission,
            target_type="operation",
            target_id=operation_id,
            target_workspace_id=operation.workspace_id,
        )
        raise _forbidden() from exc

    await _ensure_permission(
        session,
        principal=principal,
        permission=permission,
        target_type="operation",
        target_id=operation_id,
        target_workspace_id=operation.workspace_id,
        audit_on_denial=False,
    )


async def require_advice_access(
    session: AsyncSession,
    *,
    principal: Principal,
    advice_id: UUID,
    permission: Permission,
    audit_role_denial: bool = False,
) -> None:
    stmt = (
        select(AdviceCard.id, Event.workspace_id)
        .join(Event, AdviceCard.event_id == Event.id)
        .where(AdviceCard.id == advice_id)
    )
    row = (await session.execute(stmt)).one_or_none()
    if row is None:
        raise _not_found("advice", advice_id)

    _, workspace_id = row
    try:
        ensure_workspace_access(principal=principal, workspace_id=workspace_id)
    except PermissionError as exc:
        await _record_denial(
            session,
            principal=principal,
            reason="cross_workspace",
            permission=permission,
            target_type="advice",
            target_id=advice_id,
            target_workspace_id=workspace_id,
        )
        raise _forbidden() from exc

    await _ensure_permission(
        session,
        principal=principal,
        permission=permission,
        target_type="advice",
        target_id=advice_id,
        target_workspace_id=workspace_id,
        audit_on_denial=audit_role_denial,
    )
