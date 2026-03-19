import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

import OperationStatusPage from "./page";
import { getOperationStatus } from "@/server/dal/operation";

vi.mock("@/server/dal/operation", () => ({
  getOperationStatus: vi.fn(),
}));

const getOperationStatusMock = vi.mocked(getOperationStatus);

describe("OperationStatusPage", () => {
  beforeEach(() => {
    getOperationStatusMock.mockReset();
  });

  it("renders operation status details and next-step links", async () => {
    getOperationStatusMock.mockResolvedValue({
      operation: {
        id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        kind: "event_create",
        targetType: "event",
        targetId: "11111111-1111-1111-1111-111111111111",
        workflowId: "event-intake:11111111-1111-1111-1111-111111111111",
        status: "accepted",
        stage: "queued",
        progress: 0,
        errorCode: null,
        errorMessage: null,
        requestedBy: "workflow-api-operator",
        createdAt: "2026-03-19T13:00:00Z",
        updatedAt: "2026-03-19T13:00:05Z",
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await OperationStatusPage({
        params: Promise.resolve({ operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" }),
      }),
    );

    expect(markup).toContain("Operation status");
    expect(markup).toContain("event create");
    expect(markup).toContain("queued");
    expect(markup).toContain("event-intake:11111111-1111-1111-1111-111111111111");
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111"');
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111/workbench"');
    expect(markup).toContain("Cancel operation");
  });

  it("renders a recoverable error state when the operation cannot be loaded", async () => {
    getOperationStatusMock.mockResolvedValue({
      operation: null,
      error: "Operation status is temporarily unavailable.",
    });

    const markup = renderToStaticMarkup(
      await OperationStatusPage({
        params: Promise.resolve({ operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" }),
      }),
    );

    expect(markup).toContain("Operation status is temporarily unavailable.");
    expect(markup).toContain("Return to live events");
  });

  it("does not render the cancel control for terminal operations", async () => {
    getOperationStatusMock.mockResolvedValue({
      operation: {
        id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        kind: "event_create",
        targetType: "event",
        targetId: "11111111-1111-1111-1111-111111111111",
        workflowId: "event-intake:11111111-1111-1111-1111-111111111111",
        status: "cancelled",
        stage: "cancelled",
        progress: 0,
        errorCode: null,
        errorMessage: null,
        requestedBy: "workflow-api-operator",
        createdAt: "2026-03-19T13:00:00Z",
        updatedAt: "2026-03-19T13:00:05Z",
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await OperationStatusPage({
        params: Promise.resolve({ operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" }),
      }),
    );

    expect(markup).not.toContain("Cancel operation");
  });
});
