import { describe, expect, it } from "vitest";

import { routes, routeSearchParams } from "./routes";

describe("routes", () => {
  it("returns the frozen route contract", () => {
    expect(routes.home()).toBe("/");
    expect(routes.unauthorized()).toBe("/unauthorized");
    expect(routes.events.new()).toBe("/events/new");
    expect(routes.events.detail("evt-1")).toBe("/events/evt-1");
    expect(routes.events.workbench("evt-1")).toBe("/events/evt-1/workbench");
    expect(routes.events.audit("evt-1")).toBe("/events/evt-1/audit");
    expect(routes.operations.detail("op-1")).toBe("/operations/op-1");
  });

  it("preserves error query-string semantics", () => {
    expect(routeSearchParams.error).toBe("error");
    expect(routes.events.newWithError("Unable to create the event right now.")).toBe(
      "/events/new?error=Unable+to+create+the+event+right+now.",
    );
    expect(routes.operations.detailWithError("op-1", "Unable to cancel the operation right now.")).toBe(
      "/operations/op-1?error=Unable+to+cancel+the+operation+right+now.",
    );
  });
});
