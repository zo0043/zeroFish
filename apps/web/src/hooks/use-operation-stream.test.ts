import React, { act } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { queryKeys } from "@/lib/query-keys";

import { useOperationStream } from "./use-operation-stream";

function createSseResponse(body: string) {
  const normalizedBody = body.endsWith("\n\n") ? body : `${body}\n`;

  return new Response(normalizedBody, {
    status: 200,
    headers: {
      "Content-Type": "text/event-stream",
    },
  });
}

type InvalidateQueriesSpy = {
  mock: {
    calls: unknown[][];
  };
};

function getInvalidatedKeys(spy: InvalidateQueriesSpy) {
  return spy.mock.calls.map(([filters]) => {
    if (!filters || typeof filters !== "object" || !("queryKey" in filters)) {
      return null;
    }

    return filters.queryKey ?? null;
  });
}

async function flushEffects() {
  await act(async () => {
    await Promise.resolve();
  });
}

function OperationStreamHarness({
  operationId,
  fetchImpl,
  session = {
    userId: "reviewer@example.com",
    workspaceId: "00000000-0000-0000-0000-000000000001",
    roles: ["risk_manager"],
    attributes: {},
    bearerToken: "token-123",
  },
}: {
  operationId: string;
  fetchImpl: typeof fetch;
  session?: {
    userId: string;
    workspaceId: string;
    roles: string[];
    attributes: Record<string, string>;
    bearerToken: string | null;
  } | null;
}) {
  useOperationStream({
    operationId,
    fetchImpl,
    reconnectDelayMs: 1,
    session,
  });

  return null;
}

describe("useOperationStream", () => {
  let container: HTMLDivElement;
  let root: Root;

  beforeEach(() => {
    vi.useFakeTimers();
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(async () => {
    await act(async () => {
      root.unmount();
    });
    container.remove();
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("updates the operation status cache from progress events and sends Last-Event-ID on reconnect", async () => {
    const eventId = "event-1";
    const operationId = "operation-1";
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(
        createSseResponse(
          [
            "event: operation.progress",
            "id: op-evt-1",
            `data: ${JSON.stringify({
              event_id: eventId,
              operation_id: operationId,
              status: "running",
              stage: "replay_started",
              progress: 40,
            })}`,
            "",
          ].join("\n"),
        ),
      )
      .mockResolvedValueOnce(createSseResponse(""));
    const queryClient = new QueryClient();

    queryClient.setQueryData(queryKeys.operationStatus(operationId), {
      id: operationId,
      kind: "event_create",
      targetType: "event",
      targetId: eventId,
      workflowId: null,
      status: "accepted",
      stage: "queued",
      progress: 0,
      errorCode: null,
      errorMessage: null,
      requestedBy: "reviewer@example.com",
      createdAt: "2026-03-21T00:00:00Z",
      updatedAt: "2026-03-21T00:00:00Z",
    });

    await act(async () => {
      root.render(
        React.createElement(
          QueryClientProvider,
          { client: queryClient },
          React.createElement(OperationStreamHarness, { operationId, fetchImpl: fetchMock }),
        ),
      );
    });
    await flushEffects();

    expect(queryClient.getQueryData(queryKeys.operationStatus(operationId))).toMatchObject({
      status: "running",
      stage: "replay_started",
      progress: 40,
    });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1);
    });
    await flushEffects();

    expect(fetchMock.mock.calls[1]?.[1]).toMatchObject({
      headers: expect.objectContaining({
        "Last-Event-ID": "op-evt-1",
      }),
    });
  });

  it("converges on terminal completion, refreshes related queries, and ignores stale follow-up progress", async () => {
    const eventId = "event-1";
    const operationId = "operation-1";
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      createSseResponse(
        [
          "event: operation.completed",
          "id: op-evt-2",
          `data: ${JSON.stringify({
            event_id: eventId,
            operation_id: operationId,
            status: "succeeded",
            stage: "completed",
            progress: 100,
          })}`,
          "",
          "event: operation.progress",
          "id: op-evt-3",
          `data: ${JSON.stringify({
            event_id: eventId,
            operation_id: operationId,
            status: "running",
            stage: "backfill",
            progress: 90,
          })}`,
          "",
        ].join("\n"),
      ),
    );
    const queryClient = new QueryClient();
    const invalidateSpy = vi.spyOn(queryClient, "invalidateQueries");

    queryClient.setQueryData(queryKeys.operationStatus(operationId), {
      id: operationId,
      kind: "event_create",
      targetType: "event",
      targetId: eventId,
      workflowId: null,
      status: "running",
      stage: "analysis",
      progress: 55,
      errorCode: null,
      errorMessage: null,
      requestedBy: "reviewer@example.com",
      createdAt: "2026-03-21T00:00:00Z",
      updatedAt: "2026-03-21T00:00:00Z",
    });

    await act(async () => {
      root.render(
        React.createElement(
          QueryClientProvider,
          { client: queryClient },
          React.createElement(OperationStreamHarness, { operationId, fetchImpl: fetchMock }),
        ),
      );
    });
    await flushEffects();

    expect(queryClient.getQueryData(queryKeys.operationStatus(operationId))).toMatchObject({
      status: "succeeded",
      stage: "completed",
      progress: 100,
    });
    expect(getInvalidatedKeys(invalidateSpy)).toEqual([
      queryKeys.operationStatus(operationId),
      queryKeys.eventDashboard(eventId),
      queryKeys.eventWorkbench(eventId),
      queryKeys.eventExperimentComparePrefix(eventId),
    ]);
  });

  it("ignores progress events for other operations without mutating the active cache", async () => {
    const operationId = "operation-1";
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      createSseResponse(
        [
          "event: operation.progress",
          "id: op-evt-4",
          `data: ${JSON.stringify({
            event_id: "event-2",
            operation_id: "operation-2",
            status: "running",
            stage: "backfill",
            progress: 90,
          })}`,
          "",
        ].join("\n"),
      ),
    );
    const queryClient = new QueryClient();

    queryClient.setQueryData(queryKeys.operationStatus(operationId), {
      id: operationId,
      kind: "event_create",
      targetType: "event",
      targetId: "event-1",
      workflowId: null,
      status: "accepted",
      stage: "queued",
      progress: 0,
      errorCode: null,
      errorMessage: null,
      requestedBy: "reviewer@example.com",
      createdAt: "2026-03-21T00:00:00Z",
      updatedAt: "2026-03-21T00:00:00Z",
    });

    await act(async () => {
      root.render(
        React.createElement(
          QueryClientProvider,
          { client: queryClient },
          React.createElement(OperationStreamHarness, { operationId, fetchImpl: fetchMock }),
        ),
      );
    });
    await flushEffects();

    expect(queryClient.getQueryData(queryKeys.operationStatus(operationId))).toMatchObject({
      status: "accepted",
      stage: "queued",
      progress: 0,
    });
  });

  it("does not open the operation stream when the session is missing", async () => {
    const fetchMock = vi.fn<typeof fetch>();
    const queryClient = new QueryClient();

    await act(async () => {
      root.render(
        React.createElement(
          QueryClientProvider,
          { client: queryClient },
          React.createElement(OperationStreamHarness, {
            operationId: "operation-1",
            fetchImpl: fetchMock,
            session: null,
          }),
        ),
      );
    });
    await flushEffects();

    expect(fetchMock).not.toHaveBeenCalled();
  });
});
