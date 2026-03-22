import type { QueryTarget } from "@/lib/query-keys";

export const P0_SSE_EVENT_TYPES = [
  "event.version.created",
  "event.status.changed",
  "branch.updated",
  "advice.review.changed",
  "operation.progress",
  "operation.completed",
] as const;

export type P0SseEventType = (typeof P0_SSE_EVENT_TYPES)[number];

export const SSE_INVALIDATION_TARGETS: Record<P0SseEventType, readonly QueryTarget[]> = {
  "event.version.created": ["eventDashboard", "eventWorkbench", "eventAdviceSummary", "eventExperimentCompare"],
  "event.status.changed": ["eventDashboard"],
  "branch.updated": ["eventWorkbench", "eventExperimentCompare"],
  "advice.review.changed": ["eventAdviceSummary", "eventWorkbench", "eventExperimentCompare"],
  "operation.progress": ["operationStatus"],
  "operation.completed": ["operationStatus", "eventDashboard", "eventWorkbench", "eventExperimentCompare"],
};
