import { describe, expect, it } from "vitest";

import {
  canModifyBranch,
  canModifyEvent,
  canReviewAdvice,
  canViewAudit,
  permissionsForRoles,
} from "./permissions";

describe("permissionsForRoles", () => {
  it("maps the frozen P0 role matrix to web permissions", () => {
    expect(permissionsForRoles(["researcher"])).toEqual(new Set(["viewEvent"]));
    expect(permissionsForRoles(["portfolio_manager"])).toEqual(
      new Set(["viewEvent", "modifyEvent", "modifyBranch"]),
    );
    expect(permissionsForRoles(["risk_manager"])).toEqual(
      new Set(["viewEvent", "modifyEvent", "modifyBranch", "reviewAdvice", "viewAudit"]),
    );
    expect(permissionsForRoles(["admin"])).toEqual(
      new Set(["viewEvent", "modifyEvent", "modifyBranch", "reviewAdvice", "viewAudit"]),
    );
    expect(permissionsForRoles(["auditor"])).toEqual(new Set(["viewEvent", "viewAudit"]));
  });

  it("ignores unknown roles instead of inventing capabilities", () => {
    expect(permissionsForRoles(["unknown", "risk_manager"])).toEqual(
      new Set(["viewEvent", "modifyEvent", "modifyBranch", "reviewAdvice", "viewAudit"]),
    );
  });
});

describe("web permission helpers", () => {
  it("answers coarse UI capabilities from session roles", () => {
    expect(canViewAudit(["auditor"])).toBe(true);
    expect(canViewAudit(["portfolio_manager"])).toBe(false);

    expect(canReviewAdvice(["risk_manager"])).toBe(true);
    expect(canReviewAdvice(["researcher"])).toBe(false);

    expect(canModifyBranch(["portfolio_manager"])).toBe(true);
    expect(canModifyBranch(["auditor"])).toBe(false);

    expect(canModifyEvent(["admin"])).toBe(true);
    expect(canModifyEvent(["auditor"])).toBe(false);
  });
});
