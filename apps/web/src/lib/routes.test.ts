import { describe, expect, it } from "vitest";

import { ROUTE_PATTERNS, routes } from "./routes";

describe("routes contract", () => {
  it("keeps operation detail route canonical", () => {
    expect(ROUTE_PATTERNS.operationDetail).toBe("/operations/[operationId]");
    expect(routes.operationDetail("op-123")).toBe("/operations/op-123");
  });

  it("exposes event audit route helper", () => {
    expect(ROUTE_PATTERNS.eventAudit).toBe("/events/[eventId]/audit");
    expect(routes.eventAudit("evt-123")).toBe("/events/evt-123/audit");
  });

  it("keeps event dashboard/workbench helpers centralized", () => {
    expect(routes.eventDashboard("evt-456")).toBe("/events/evt-456");
    expect(routes.eventWorkbench("evt-456")).toBe("/events/evt-456/workbench");
  });
});
