export const sseEventTypes = {
  eventVersionCreated: "event.version.created",
  eventStateChanged: "event.state.changed",
  branchUpdated: "branch.updated",
  adviceReviewChanged: "advice.review.changed",
  operationProgress: "operation.progress",
  operationCompleted: "operation.completed",
} as const;

export type SseEventType = (typeof sseEventTypes)[keyof typeof sseEventTypes];

export const sseInvalidationTargets = {
  [sseEventTypes.eventVersionCreated]: ["events.detail", "events.dashboard", "events.workbench"],
  [sseEventTypes.eventStateChanged]: ["events.detail", "events.dashboard"],
  [sseEventTypes.branchUpdated]: ["events.workbench"],
  [sseEventTypes.adviceReviewChanged]: ["events.workbench", "events.audit"],
  [sseEventTypes.operationProgress]: ["operations.detail"],
  [sseEventTypes.operationCompleted]: ["operations.detail", "events.dashboard", "events.workbench"],
} as const satisfies Record<SseEventType, readonly string[]>;
