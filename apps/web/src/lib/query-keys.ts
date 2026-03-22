export const queryKeys = {
  eventDashboard: (eventId: string) => ["event", "dashboard", eventId] as const,
  eventWorkbench: (eventId: string) => ["event", "workbench", eventId] as const,
  eventExperimentCompare: (eventId: string, branchId: string, versionId: string) =>
    ["event", "experiment-compare", eventId, branchId, versionId] as const,
  eventExperimentComparePrefix: (eventId: string) => ["event", "experiment-compare", eventId] as const,
  eventAdviceSummary: (eventId: string) => ["event", "advice-summary", eventId] as const,
  eventAudit: (eventId: string) => ["event", "audit", eventId] as const,
  operationStatus: (operationId: string) => ["operation", "status", operationId] as const,
};

export type QueryTarget = keyof typeof queryKeys;
