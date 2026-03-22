import React, { act } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { queryKeys } from "@/lib/query-keys";

import { useEventStream } from "./use-event-stream";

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

function EventStreamHarness({
  eventId,
  fetchImpl,
  session = {
    userId: "reviewer@example.com",
    workspaceId: "00000000-0000-0000-0000-000000000001",
    roles: ["risk_manager"],
    attributes: {},
    bearerToken: "token-123",
  },
}: {
  eventId: string;
  fetchImpl: typeof fetch;
  session?: {
    userId: string;
    workspaceId: string;
    roles: string[];
    attributes: Record<string, string>;
    bearerToken: string | null;
  } | null;
}) {
  useEventStream({
    eventId,
    fetchImpl,
    reconnectDelayMs: 1,
    session,
  });

  return null;
}

describe("useEventStream", () => {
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

  it("invalidates only the mapped event queries for advice review changes", async () => {
    const eventId = "event-1";
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      createSseResponse(
        [
          "event: advice.review.changed",
          "id: evt-1",
          `data: ${JSON.stringify({ event_id: eventId, advice_id: "advice-1" })}`,
          "",
        ].join("\n"),
      ),
    );
    const queryClient = new QueryClient();
    const invalidateSpy = vi.spyOn(queryClient, "invalidateQueries");

    await act(async () => {
      root.render(
        React.createElement(
          QueryClientProvider,
          { client: queryClient },
          React.createElement(EventStreamHarness, { eventId, fetchImpl: fetchMock }),
        ),
      );
    });
    await flushEffects();

    expect(getInvalidatedKeys(invalidateSpy)).toEqual([
      queryKeys.eventAdviceSummary(eventId),
      queryKeys.eventWorkbench(eventId),
      queryKeys.eventExperimentComparePrefix(eventId),
    ]);
    expect(getInvalidatedKeys(invalidateSpy)).not.toContainEqual(queryKeys.eventDashboard(eventId));
    expect(getInvalidatedKeys(invalidateSpy)).not.toContainEqual(queryKeys.eventAudit(eventId));
  });

  it("suppresses duplicate deliveries and reconnects with Last-Event-ID", async () => {
    const eventId = "event-1";
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(
        createSseResponse(
          [
            "event: advice.review.changed",
            "id: evt-1",
            `data: ${JSON.stringify({ event_id: eventId, advice_id: "advice-1" })}`,
            "",
          ].join("\n"),
        ),
      )
      .mockResolvedValueOnce(
        createSseResponse(
          [
            "event: advice.review.changed",
            "id: evt-1",
            `data: ${JSON.stringify({ event_id: eventId, advice_id: "advice-1" })}`,
            "",
            "event: event.status.changed",
            "id: evt-2",
            `data: ${JSON.stringify({ event_id: eventId, status: "active" })}`,
            "",
          ].join("\n"),
        ),
      );
    const queryClient = new QueryClient();
    const invalidateSpy = vi.spyOn(queryClient, "invalidateQueries");

    await act(async () => {
      root.render(
        React.createElement(
          QueryClientProvider,
          { client: queryClient },
          React.createElement(EventStreamHarness, { eventId, fetchImpl: fetchMock }),
        ),
      );
    });
    await flushEffects();

    expect(getInvalidatedKeys(invalidateSpy)).toEqual([
      queryKeys.eventAdviceSummary(eventId),
      queryKeys.eventWorkbench(eventId),
      queryKeys.eventExperimentComparePrefix(eventId),
    ]);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1);
    });
    await flushEffects();

    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[1]?.[1]).toMatchObject({
      headers: expect.objectContaining({
        "Last-Event-ID": "evt-1",
      }),
    });
    expect(getInvalidatedKeys(invalidateSpy)).toEqual([
      queryKeys.eventAdviceSummary(eventId),
      queryKeys.eventWorkbench(eventId),
      queryKeys.eventExperimentComparePrefix(eventId),
      queryKeys.eventDashboard(eventId),
    ]);
  });

  it("refreshes dashboard, workbench, and advice queries when a new event version arrives", async () => {
    const eventId = "event-1";
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      createSseResponse(
        [
          "event: event.version.created",
          "id: evt-3",
          `data: ${JSON.stringify({ event_id: eventId, version_id: "version-2" })}`,
          "",
        ].join("\n"),
      ),
    );
    const queryClient = new QueryClient();
    const invalidateSpy = vi.spyOn(queryClient, "invalidateQueries");

    await act(async () => {
      root.render(
        React.createElement(
          QueryClientProvider,
          { client: queryClient },
          React.createElement(EventStreamHarness, { eventId, fetchImpl: fetchMock }),
        ),
      );
    });
    await flushEffects();

    expect(getInvalidatedKeys(invalidateSpy)).toEqual([
      queryKeys.eventDashboard(eventId),
      queryKeys.eventWorkbench(eventId),
      queryKeys.eventAdviceSummary(eventId),
      queryKeys.eventExperimentComparePrefix(eventId),
    ]);
  });

  it("refreshes only the workbench query for branch updates on the active event", async () => {
    const eventId = "event-1";
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      createSseResponse(
        [
          "event: branch.updated",
          "id: evt-4",
          `data: ${JSON.stringify({ event_id: eventId, branch_id: "branch-2" })}`,
          "",
        ].join("\n"),
      ),
    );
    const queryClient = new QueryClient();
    const invalidateSpy = vi.spyOn(queryClient, "invalidateQueries");

    await act(async () => {
      root.render(
        React.createElement(
          QueryClientProvider,
          { client: queryClient },
          React.createElement(EventStreamHarness, { eventId, fetchImpl: fetchMock }),
        ),
      );
    });
    await flushEffects();

    expect(getInvalidatedKeys(invalidateSpy)).toEqual([
      queryKeys.eventWorkbench(eventId),
      queryKeys.eventExperimentComparePrefix(eventId),
    ]);
    expect(getInvalidatedKeys(invalidateSpy)).not.toContainEqual(queryKeys.eventDashboard(eventId));
    expect(getInvalidatedKeys(invalidateSpy)).not.toContainEqual(queryKeys.eventAdviceSummary(eventId));
  });
});
