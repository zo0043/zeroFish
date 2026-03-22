import { describe, expect, it } from "vitest";

import { P0_SSE_EVENT_TYPES, SSE_INVALIDATION_TARGETS } from "./events";

describe("SSE contract", () => {
  it("freezes the P0 SSE event taxonomy", () => {
    expect(P0_SSE_EVENT_TYPES).toEqual([
      "event.version.created",
      "event.status.changed",
      "branch.updated",
      "advice.review.changed",
      "operation.progress",
      "operation.completed",
    ]);
  });

  it("maps each SSE event to explicit query invalidation targets", () => {
    expect(SSE_INVALIDATION_TARGETS).toEqual({
      "event.version.created": ["eventDashboard", "eventWorkbench", "eventAdviceSummary"],
      "event.status.changed": ["eventDashboard"],
      "branch.updated": ["eventWorkbench"],
      "advice.review.changed": ["eventAdviceSummary", "eventWorkbench"],
      "operation.progress": ["operationStatus"],
      "operation.completed": ["operationStatus", "eventDashboard", "eventWorkbench"],
    });
  });
});
