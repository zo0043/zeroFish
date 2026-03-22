export const CORRELATION_ID_HEADER = "X-Correlation-ID";

const TRACEPARENT_HEADER = "traceparent";
const TRACEPARENT_PATTERN = /^[\da-f]{2}-([\da-f]{32})-[\da-f]{16}-[\da-f]{2}$/i;

export type TraceContext = {
  correlationId: string;
  headers: Record<string, string>;
};

type TraceInit = {
  correlationId?: string | null;
  headers?: HeadersInit | null;
};

function normalizeCorrelationId(value?: string | null): string | null {
  if (!value) {
    return null;
  }
  const normalized = value.trim().toLowerCase();
  return normalized.length > 0 ? normalized : null;
}

function extractTraceparentCorrelationId(value?: string | null): string | null {
  if (!value) {
    return null;
  }
  const match = value.trim().match(TRACEPARENT_PATTERN);
  if (!match) {
    return null;
  }
  const traceId = match[1].toLowerCase();
  return traceId === "0".repeat(32) ? null : traceId;
}

export function createCorrelationId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID().replace(/-/g, "");
  }
  const random = Math.random().toString(16).slice(2);
  const timestamp = Date.now().toString(16);
  return (random + timestamp).slice(0, 32).padEnd(32, "0");
}

export function resolveCorrelationId(init?: TraceInit): string {
  const explicit = normalizeCorrelationId(init?.correlationId);
  if (explicit) {
    return explicit;
  }

  const headers = new Headers(init?.headers ?? undefined);
  const headerValue = normalizeCorrelationId(headers.get(CORRELATION_ID_HEADER));
  if (headerValue) {
    return headerValue;
  }

  const traceparentValue = extractTraceparentCorrelationId(headers.get(TRACEPARENT_HEADER));
  if (traceparentValue) {
    return traceparentValue;
  }

  return createCorrelationId();
}

export function createTraceContext(init?: TraceInit): TraceContext {
  const correlationId = resolveCorrelationId(init);
  return {
    correlationId,
    headers: {
      [CORRELATION_ID_HEADER]: correlationId,
    },
  };
}
