export const queryKeys = {
  events: {
    all: ["events"] as const,
    lists: () => [...queryKeys.events.all, "list"] as const,
    list: (params: { limit?: number } = {}) => [...queryKeys.events.lists(), params] as const,
    detail: (eventId: string) => [...queryKeys.events.all, "detail", eventId] as const,
    dashboard: (eventId: string) => [...queryKeys.events.detail(eventId), "dashboard"] as const,
    workbench: (eventId: string) => [...queryKeys.events.detail(eventId), "workbench"] as const,
    audit: (eventId: string) => [...queryKeys.events.detail(eventId), "audit"] as const,
  },
  operations: {
    all: ["operations"] as const,
    detail: (operationId: string) => [...queryKeys.operations.all, "detail", operationId] as const,
  },
} as const;
