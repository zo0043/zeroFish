from __future__ import annotations

from collections.abc import Iterable
from typing import Literal, cast

from app.infrastructure.auth.principal import P0Role

Permission = Literal[
    "view_event",
    "modify_event",
    "modify_branch",
    "review_advice",
    "view_audit",
]

P0_ROLES: tuple[P0Role, ...] = (
    "researcher",
    "portfolio_manager",
    "risk_manager",
    "admin",
    "auditor",
)

ROLE_PERMISSIONS: dict[P0Role, frozenset[Permission]] = {
    "researcher": frozenset({"view_event"}),
    "portfolio_manager": frozenset({"view_event", "modify_event", "modify_branch"}),
    "risk_manager": frozenset({"view_event", "modify_event", "modify_branch", "review_advice", "view_audit"}),
    "admin": frozenset({"view_event", "modify_event", "modify_branch", "review_advice", "view_audit"}),
    "auditor": frozenset({"view_event", "view_audit"}),
}


def is_known_role(role: str) -> bool:
    return role in P0_ROLES


def _iter_known_roles(roles: Iterable[str]) -> Iterable[P0Role]:
    for role in roles:
        if is_known_role(role):
            yield cast(P0Role, role)


def permissions_for_roles(roles: Iterable[str]) -> set[Permission]:
    permissions: set[Permission] = set()
    for role in _iter_known_roles(roles):
        permissions.update(ROLE_PERMISSIONS[role])
    return permissions


def has_permission(roles: Iterable[str], permission: Permission) -> bool:
    return permission in permissions_for_roles(roles)


def can_view_event(roles: Iterable[str]) -> bool:
    return has_permission(roles, "view_event")


def can_modify_event(roles: Iterable[str]) -> bool:
    return has_permission(roles, "modify_event")


def can_modify_branch(roles: Iterable[str]) -> bool:
    return has_permission(roles, "modify_branch")


def can_review_advice(roles: Iterable[str]) -> bool:
    return has_permission(roles, "review_advice")


def can_view_audit(roles: Iterable[str]) -> bool:
    return has_permission(roles, "view_audit")
