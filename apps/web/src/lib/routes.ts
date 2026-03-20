const HOME_ROUTE = "/";
const UNAUTHORIZED_ROUTE = "/unauthorized";
const EVENTS_ROUTE = "/events";
const OPERATIONS_ROUTE = "/operations";
const ERROR_PARAM = "error";

function withSearchParam(path: string, name: string, value: string) {
  const params = new URLSearchParams({
    [name]: value,
  });
  return `${path}?${params.toString()}`;
}

export const routes = {
  home() {
    return HOME_ROUTE;
  },
  unauthorized() {
    return UNAUTHORIZED_ROUTE;
  },
  events: {
    base() {
      return EVENTS_ROUTE;
    },
    new() {
      return `${EVENTS_ROUTE}/new`;
    },
    newWithError(error: string) {
      return withSearchParam(`${EVENTS_ROUTE}/new`, ERROR_PARAM, error);
    },
    detail(eventId: string) {
      return `${EVENTS_ROUTE}/${eventId}`;
    },
    workbench(eventId: string) {
      return `${EVENTS_ROUTE}/${eventId}/workbench`;
    },
    audit(eventId: string) {
      return `${EVENTS_ROUTE}/${eventId}/audit`;
    },
  },
  operations: {
    detail(operationId: string) {
      return `${OPERATIONS_ROUTE}/${operationId}`;
    },
    detailWithError(operationId: string, error: string) {
      return withSearchParam(`${OPERATIONS_ROUTE}/${operationId}`, ERROR_PARAM, error);
    },
  },
} as const;

export const routeSearchParams = {
  error: ERROR_PARAM,
} as const;
