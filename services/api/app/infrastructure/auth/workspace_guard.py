from __future__ import annotations

from uuid import UUID

from app.infrastructure.auth.principal import Principal


def is_workspace_member(principal: Principal, workspace_id: UUID) -> bool:
    return principal.workspace_id == workspace_id
