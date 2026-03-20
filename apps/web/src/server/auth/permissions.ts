import type { ServerSession } from "./session";

const FROZEN_ROLES = ["researcher", "portfolio_manager", "risk_manager", "admin", "auditor"] as const;

type FrozenRole = (typeof FROZEN_ROLES)[number];

type PermissionSubject = Pick<ServerSession, "roles"> | null | undefined;

function hasAnyRole(subject: PermissionSubject, allowedRoles: readonly FrozenRole[]) {
  if (!subject) {
    return false;
  }

  return allowedRoles.some((role) => subject.roles.includes(role));
}

export function canViewAudit(subject: PermissionSubject) {
  return hasAnyRole(subject, ["auditor", "admin"]);
}

export function canReviewAdvice(subject: PermissionSubject) {
  return hasAnyRole(subject, ["risk_manager", "admin"]);
}

export function canModifyBranch(subject: PermissionSubject) {
  return hasAnyRole(subject, ["researcher", "admin"]);
}
