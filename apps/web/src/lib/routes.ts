export const ROUTE_PATTERNS = {
  operationDetail: "/operations/[operationId]",
  eventAudit: "/events/[eventId]/audit",
  eventCompare: "/events/[eventId]/compare",
} as const;

export const routes = {
  eventsHome: () => "/",
  eventCreate: () => "/events/new",
  eventDashboard: (eventId: string) => `/events/${eventId}`,
  eventWorkbench: (eventId: string) => `/events/${eventId}/workbench`,
  eventAudit: (eventId: string) => `/events/${eventId}/audit`,
  eventCompare: (eventId: string, branchId: string, versionId: string) =>
    `/events/${eventId}/compare?branchId=${encodeURIComponent(branchId)}&versionId=${encodeURIComponent(versionId)}`,
  operationDetail: (operationId: string) => `/operations/${operationId}`,
  unauthorized: () => "/unauthorized",
};
