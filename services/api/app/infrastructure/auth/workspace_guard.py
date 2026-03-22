from __future__ import annotations

from typing import Protocol
from uuid import UUID

from app.infrastructure.auth.principal import Principal


class WorkspaceScoped(Protocol):
    workspace_id: UUID


def belongs_to_workspace(*, principal: Principal, workspace_id: UUID) -> bool:
    return principal.workspace_id == workspace_id


def ensure_workspace_access(*, principal: Principal, workspace_id: UUID) -> None:
    if not belongs_to_workspace(principal=principal, workspace_id=workspace_id):
        raise PermissionError("Cross-workspace access is forbidden")


def ensure_resource_access(*, principal: Principal, resource: WorkspaceScoped) -> None:
    ensure_workspace_access(principal=principal, workspace_id=resource.workspace_id)
