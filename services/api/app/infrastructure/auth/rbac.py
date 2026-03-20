from __future__ import annotations

from collections.abc import Iterable

from fastapi import HTTPException, status

from app.infrastructure.auth.principal import Principal
from app.infrastructure.auth.principal import FROZEN_ROLES


def get_frozen_roles() -> tuple[str, ...]:
    return FROZEN_ROLES


def normalize_roles(roles: Iterable[str]) -> tuple[str, ...]:
    known_roles = set(FROZEN_ROLES)
    normalized = tuple(role for role in roles if role in known_roles)
    if normalized:
        return normalized
    return ("admin",)


def has_any_role(principal: Principal, allowed_roles: Iterable[str]) -> bool:
    allowed = set(allowed_roles)
    return any(role in allowed for role in principal.roles)


def require_roles(principal: Principal, allowed_roles: Iterable[str], *, action: str) -> None:
    if has_any_role(principal, allowed_roles):
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"You do not have permission to {action}.",
    )


def require_audit_access(principal: Principal) -> None:
    require_roles(principal, ("auditor", "admin"), action="view event audit")


def require_advice_review_access(principal: Principal) -> None:
    require_roles(principal, ("risk_manager", "admin"), action="review advice")


def require_branch_modification_access(principal: Principal) -> None:
    require_roles(principal, ("researcher", "admin"), action="modify scenario branches")


def require_event_creation_access(principal: Principal) -> None:
    require_roles(principal, ("researcher", "admin"), action="create events")


def require_evidence_attachment_access(principal: Principal) -> None:
    require_roles(principal, ("researcher", "admin"), action="attach evidence")


def require_re_evaluation_access(principal: Principal) -> None:
    require_roles(principal, ("portfolio_manager", "admin"), action="request event re-evaluation")


def require_event_status_change_access(principal: Principal) -> None:
    require_roles(principal, ("risk_manager", "admin"), action="change event status")
