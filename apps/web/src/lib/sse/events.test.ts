import { describe, expect, it } from "vitest";

import { sseEventTypes, sseInvalidationTargets } from "./events";

describe("sseEventTypes", () => {
  it("matches the frozen realtime taxonomy", () => {
    expect(sseEventTypes).toEqual({
      eventVersionCreated: "event.version.created",
      eventStateChanged: "event.state.changed",
      branchUpdated: "branch.updated",
      adviceReviewChanged: "advice.review.changed",
      operationProgress: "operation.progress",
      operationCompleted: "operation.completed",
    });
  });

  it("maps every event to explicit invalidation targets", () => {
    expect(sseInvalidationTargets["event.version.created"]).toEqual([
      "events.detail",
      "events.dashboard",
      "events.workbench",
    ]);
    expect(sseInvalidationTargets["event.state.changed"]).toEqual(["events.detail", "events.dashboard"]);
    expect(sseInvalidationTargets["branch.updated"]).toEqual(["events.workbench"]);
    expect(sseInvalidationTargets["advice.review.changed"]).toEqual(["events.workbench", "events.audit"]);
    expect(sseInvalidationTargets["operation.progress"]).toEqual(["operations.detail"]);
    expect(sseInvalidationTargets["operation.completed"]).toEqual([
      "operations.detail",
      "events.dashboard",
      "events.workbench",
    ]);
  });
});
