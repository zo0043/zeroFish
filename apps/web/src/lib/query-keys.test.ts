import { describe, expect, it } from "vitest";

import { queryKeys } from "./query-keys";

describe("query key contract", () => {
  it("returns stable event query key taxonomy", () => {
    expect(queryKeys.eventDashboard("evt-1")).toEqual(["event", "dashboard", "evt-1"]);
    expect(queryKeys.eventWorkbench("evt-1")).toEqual(["event", "workbench", "evt-1"]);
    expect(queryKeys.eventAdviceSummary("evt-1")).toEqual(["event", "advice-summary", "evt-1"]);
    expect(queryKeys.eventAudit("evt-1")).toEqual(["event", "audit", "evt-1"]);
  });

  it("returns stable operation query key taxonomy", () => {
    expect(queryKeys.operationStatus("op-1")).toEqual(["operation", "status", "op-1"]);
  });
});
