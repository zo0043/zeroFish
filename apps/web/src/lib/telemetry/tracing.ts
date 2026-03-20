export const TRACE_REQUEST_ID_HEADER = "X-Request-ID";
export const TRACE_CORRELATION_ID_HEADER = "X-Correlation-ID";
export const TRACE_ID_HEADER = "X-Trace-ID";

export type BrowserTraceContext = {
  requestId: string;
  correlationId: string;
  traceId: string;
};

type PartialTraceContext = Partial<BrowserTraceContext>;

function newTraceId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID().replaceAll("-", "");
  }
  return Math.random().toString(16).slice(2).padEnd(32, "0").slice(0, 32);
}

export function createBrowserTraceContext(seed: PartialTraceContext = {}): BrowserTraceContext {
  const requestId = seed.requestId ?? newTraceId();
  return {
    requestId,
    correlationId: seed.correlationId ?? requestId,
    traceId: seed.traceId ?? newTraceId(),
  };
}

export function toTraceHeaders(traceContext: BrowserTraceContext): Record<string, string> {
  return {
    [TRACE_REQUEST_ID_HEADER]: traceContext.requestId,
    [TRACE_CORRELATION_ID_HEADER]: traceContext.correlationId,
    [TRACE_ID_HEADER]: traceContext.traceId,
  };
}

export function mergeTraceHeaders(
  headers: HeadersInit | undefined,
  traceContext: BrowserTraceContext,
): Headers {
  const merged = new Headers(headers);
  const traceHeaders = toTraceHeaders(traceContext);
  for (const [headerName, headerValue] of Object.entries(traceHeaders)) {
    merged.set(headerName, headerValue);
  }
  return merged;
}
