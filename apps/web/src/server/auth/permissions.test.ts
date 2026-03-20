import { describe, expect, it } from "vitest";

import type { ServerSession } from "./session";
import { canModifyBranch, canReviewAdvice, canViewAudit } from "./permissions";

function createSession(roles: ServerSession["roles"]): ServerSession {
  return {
    userId: "user-1",
    workspaceId: "workspace-1",
    roles,
    attributes: {},
    token: "token",
  };
}

describe("permissions", () => {
  it("allows auditors and admins to view audit data", () => {
    expect(canViewAudit(createSession(["auditor"]))).toBe(true);
    expect(canViewAudit(createSession(["admin"]))).toBe(true);
  });

  it("denies audit access without an audit role", () => {
    expect(canViewAudit(createSession(["researcher"]))).toBe(false);
    expect(canViewAudit(createSession(["risk_manager"]))).toBe(false);
    expect(canViewAudit(null)).toBe(false);
  });

  it("allows risk managers and admins to review advice", () => {
    expect(canReviewAdvice(createSession(["risk_manager"]))).toBe(true);
    expect(canReviewAdvice(createSession(["admin"]))).toBe(true);
  });

  it("denies advice review for non-review roles", () => {
    expect(canReviewAdvice(createSession(["researcher"]))).toBe(false);
    expect(canReviewAdvice(createSession(["portfolio_manager"]))).toBe(false);
    expect(canReviewAdvice(createSession(["auditor"]))).toBe(false);
    expect(canReviewAdvice(undefined)).toBe(false);
  });

  it("allows researchers and admins to modify branches", () => {
    expect(canModifyBranch(createSession(["researcher"]))).toBe(true);
    expect(canModifyBranch(createSession(["admin"]))).toBe(true);
  });

  it("denies branch modification for read-only and review-only roles", () => {
    expect(canModifyBranch(createSession(["portfolio_manager"]))).toBe(false);
    expect(canModifyBranch(createSession(["risk_manager"]))).toBe(false);
    expect(canModifyBranch(createSession(["auditor"]))).toBe(false);
  });

  it("allows access when any matching role is present", () => {
    expect(canViewAudit(createSession(["researcher", "auditor"]))).toBe(true);
    expect(canReviewAdvice(createSession(["portfolio_manager", "risk_manager"]))).toBe(true);
    expect(canModifyBranch(createSession(["auditor", "researcher"]))).toBe(true);
  });
});
