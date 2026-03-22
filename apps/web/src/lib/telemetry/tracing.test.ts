import { describe, expect, it } from "vitest";

import { CORRELATION_ID_HEADER, createTraceContext, resolveCorrelationId } from "./tracing";

describe("telemetry tracing contract", () => {
  it("uses explicit correlation ids when provided", () => {
    const correlationId = resolveCorrelationId({ correlationId: "Trace-Web-001" });

    expect(correlationId).toBe("trace-web-001");
  });

  it("falls back to traceparent when correlation header is absent", () => {
    const correlationId = resolveCorrelationId({
      headers: {
        traceparent: "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01",
      },
    });

    expect(correlationId).toBe("0af7651916cd43dd8448eb211c80319c");
  });

  it("creates trace headers with stable correlation id", () => {
    const context = createTraceContext({ correlationId: "Web-Contract-123" });

    expect(context.correlationId).toBe("web-contract-123");
    expect(context.headers).toEqual({
      [CORRELATION_ID_HEADER]: "web-contract-123",
    });
  });
});
