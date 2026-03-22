export const queryKeys = {
  eventDashboard: (eventId: string) => ["event", "dashboard", eventId] as const,
  eventWorkbench: (eventId: string) => ["event", "workbench", eventId] as const,
  eventAdviceSummary: (eventId: string) => ["event", "advice-summary", eventId] as const,
  eventAudit: (eventId: string) => ["event", "audit", eventId] as const,
  operationStatus: (operationId: string) => ["operation", "status", operationId] as const,
};

export type QueryTarget = keyof typeof queryKeys;
