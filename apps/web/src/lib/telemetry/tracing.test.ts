import { describe, expect, it } from "vitest";

import {
  TRACE_CORRELATION_ID_HEADER,
  TRACE_ID_HEADER,
  TRACE_REQUEST_ID_HEADER,
  createBrowserTraceContext,
  mergeTraceHeaders,
  toTraceHeaders,
} from "./tracing";

describe("browser tracing", () => {
  it("creates a complete trace context from a partial seed", () => {
    const traceContext = createBrowserTraceContext({
      requestId: "req-123",
    });

    expect(traceContext.requestId).toBe("req-123");
    expect(traceContext.correlationId).toBe("req-123");
    expect(traceContext.traceId).toHaveLength(32);
  });

  it("exports the expected trace headers", () => {
    expect(
      toTraceHeaders({
        requestId: "req-1",
        correlationId: "corr-1",
        traceId: "trace-1",
      }),
    ).toEqual({
      [TRACE_REQUEST_ID_HEADER]: "req-1",
      [TRACE_CORRELATION_ID_HEADER]: "corr-1",
      [TRACE_ID_HEADER]: "trace-1",
    });
  });

  it("merges trace headers into existing header sets", () => {
    const merged = mergeTraceHeaders(
      {
        Accept: "application/json",
      },
      {
        requestId: "req-1",
        correlationId: "corr-1",
        traceId: "trace-1",
      },
    );

    expect(merged.get("Accept")).toBe("application/json");
    expect(merged.get(TRACE_REQUEST_ID_HEADER)).toBe("req-1");
    expect(merged.get(TRACE_CORRELATION_ID_HEADER)).toBe("corr-1");
    expect(merged.get(TRACE_ID_HEADER)).toBe("trace-1");
  });
});
