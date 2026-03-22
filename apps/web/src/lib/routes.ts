export const ROUTE_PATTERNS = {
  operationDetail: "/operations/[operationId]",
  eventAudit: "/events/[eventId]/audit",
} as const;

export const routes = {
  eventsHome: () => "/",
  eventCreate: () => "/events/new",
  eventDashboard: (eventId: string) => `/events/${eventId}`,
  eventWorkbench: (eventId: string) => `/events/${eventId}/workbench`,
  eventAudit: (eventId: string) => `/events/${eventId}/audit`,
  operationDetail: (operationId: string) => `/operations/${operationId}`,
  unauthorized: () => "/unauthorized",
};
