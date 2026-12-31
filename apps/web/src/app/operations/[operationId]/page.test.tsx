import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

import OperationStatusPage, { generateMetadata } from "./page";
import { resolveServerSession } from "@/server/auth/__init__";
import { getOperationStatus } from "@/server/dal/operation";

vi.mock("@/server/auth/__init__", () => ({
  resolveServerSession: vi.fn(),
}));

vi.mock("@/server/dal/operation", () => ({
  getOperationStatus: vi.fn(),
}));

const getOperationStatusMock = vi.mocked(getOperationStatus);
const resolveServerSessionMock = vi.mocked(resolveServerSession);

describe("OperationStatusPage", () => {
  beforeEach(() => {
    getOperationStatusMock.mockReset();
    resolveServerSessionMock.mockReset();
    resolveServerSessionMock.mockResolvedValue({
      userId: "reviewer@example.com",
      workspaceId: "00000000-0000-0000-0000-000000000001",
      roles: ["portfolio_manager"],
      attributes: {},
      bearerToken: null,
    });
  });

  it("renders the unauthorized boundary when the session is missing", async () => {
    resolveServerSessionMock.mockResolvedValue(null);

    const markup = renderToStaticMarkup(
      await OperationStatusPage({
        params: Promise.resolve({ operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" }),
      }),
    );

    expect(markup).toContain("Access denied");
    expect(getOperationStatusMock).not.toHaveBeenCalled();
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
        compareContext: null,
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
        compareContext: null,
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

  it("renders operation-only recovery guidance for non-event targets", async () => {
    getOperationStatusMock.mockResolvedValue({
      operation: {
        id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        kind: "projection_refresh",
        targetType: "analysis_job",
        targetId: "job-123",
        workflowId: "projection-refresh:job-123",
        status: "running",
        stage: "analysis",
        progress: 55,
        errorCode: null,
        errorMessage: "Unable to cancel the operation right now.",
        compareContext: null,
        requestedBy: "workflow-api-operator",
        createdAt: "2026-03-19T13:00:00Z",
        updatedAt: "2026-03-19T13:00:05Z",
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await OperationStatusPage({
        params: Promise.resolve({ operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" }),
        searchParams: Promise.resolve({ error: "Unable to cancel the operation right now." }),
      }),
    );

    expect(markup).toContain("projection refresh");
    expect(markup).toContain("Unable to cancel the operation right now.");
    expect(markup).toContain("This operation is not attached to an event detail flow.");
    expect(markup).not.toContain("Open event dashboard");
    expect(markup).not.toContain("Open event workbench");
  });

  it("renders an experiment compare link when compare context is available", async () => {
    getOperationStatusMock.mockResolvedValue({
      operation: {
        id: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
        kind: "experiment_run",
        targetType: "experiment",
        targetId: "33333333-3333-3333-3333-333333333333",
        workflowId: "experiment-run:11111111-1111-1111-1111-111111111111:bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
        status: "succeeded",
        stage: "completed",
        progress: 100,
        errorCode: null,
        errorMessage: null,
        compareContext: {
          eventId: "11111111-1111-1111-1111-111111111111",
          branchId: "33333333-3333-3333-3333-333333333333",
          versionId: "22222222-2222-2222-2222-222222222222",
        },
        requestedBy: "experiment-operator",
        createdAt: "2026-03-19T13:00:00Z",
        updatedAt: "2026-03-19T13:00:05Z",
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await OperationStatusPage({
        params: Promise.resolve({ operationId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb" }),
      }),
    );

    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111/compare?branchId=33333333-3333-3333-3333-333333333333&amp;versionId=22222222-2222-2222-2222-222222222222"');
    expect(markup).toContain("Open experiment compare");
  });

  it("generates metadata from formatted operation kind with Operation status context", async () => {
    getOperationStatusMock.mockResolvedValue({
      operation: {
        id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        kind: "experiment_run",
        targetType: "experiment",
        targetId: "33333333-3333-3333-3333-333333333333",
        workflowId: null,
        status: "running",
        stage: "analysis",
        progress: 50,
        errorCode: null,
        errorMessage: null,
        compareContext: null,
        requestedBy: "operator",
        createdAt: "2026-03-19T13:00:00Z",
        updatedAt: "2026-03-19T13:00:05Z",
      },
      error: null,
    });

    await expect(
      generateMetadata({
        params: Promise.resolve({ operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" }),
      }),
    ).resolves.toEqual({ title: "Experiment run | Operation status" });
  });

  it("falls back to Operation status when unavailable and Access denied when unauthenticated", async () => {
    getOperationStatusMock.mockResolvedValueOnce({
      operation: null,
      error: "Operation status is temporarily unavailable.",
    });

    await expect(
      generateMetadata({
        params: Promise.resolve({ operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" }),
      }),
    ).resolves.toEqual({ title: "Operation status" });

    getOperationStatusMock.mockReset();
    resolveServerSessionMock.mockResolvedValue(null);

    await expect(
      generateMetadata({
        params: Promise.resolve({ operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" }),
      }),
    ).resolves.toEqual({ title: "Access denied" });

    expect(getOperationStatusMock).not.toHaveBeenCalled();
  });
});
