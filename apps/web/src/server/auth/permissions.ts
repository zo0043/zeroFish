import type { ServerSession } from "./session";

export type WebRole = "researcher" | "portfolio_manager" | "risk_manager" | "admin" | "auditor";
export type WebPermission = "viewEvent" | "modifyEvent" | "modifyBranch" | "reviewAdvice" | "viewAudit";

const ROLE_PERMISSIONS: Record<WebRole, readonly WebPermission[]> = {
  researcher: ["viewEvent"],
  portfolio_manager: ["viewEvent", "modifyEvent", "modifyBranch"],
  risk_manager: ["viewEvent", "modifyEvent", "modifyBranch", "reviewAdvice", "viewAudit"],
  admin: ["viewEvent", "modifyEvent", "modifyBranch", "reviewAdvice", "viewAudit"],
  auditor: ["viewEvent", "viewAudit"],
};

type SessionRolesInput = Pick<ServerSession, "roles"> | Iterable<string> | null | undefined;

export function permissionsForRoles(input: SessionRolesInput): Set<WebPermission> {
  const permissions = new Set<WebPermission>();

  for (const role of resolveRoles(input)) {
    if (!isWebRole(role)) {
      continue;
    }

    const grantedPermissions = ROLE_PERMISSIONS[role];
    for (const permission of grantedPermissions) {
      permissions.add(permission);
    }
  }

  return permissions;
}

export function hasPermission(input: SessionRolesInput, permission: WebPermission): boolean {
  return permissionsForRoles(input).has(permission);
}

export function canViewAudit(input: SessionRolesInput): boolean {
  return hasPermission(input, "viewAudit");
}

export function canReviewAdvice(input: SessionRolesInput): boolean {
  return hasPermission(input, "reviewAdvice");
}

export function canModifyBranch(input: SessionRolesInput): boolean {
  return hasPermission(input, "modifyBranch");
}

export function canModifyEvent(input: SessionRolesInput): boolean {
  return hasPermission(input, "modifyEvent");
}

function resolveRoles(input: SessionRolesInput): string[] {
  if (!input) {
    return [];
  }

  if ("roles" in input) {
    return input.roles;
  }

  return Array.from(input);
}

function isWebRole(role: string): role is WebRole {
  return role in ROLE_PERMISSIONS;
}
