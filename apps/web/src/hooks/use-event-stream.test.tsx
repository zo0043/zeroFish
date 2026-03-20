import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React, { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { queryKeys } from "@/lib/query-keys";
import { sseEventTypes } from "@/lib/sse/events";

import { useEventStream } from "./use-event-stream";

vi.mock("next/navigation", () => ({
  usePathname: vi.fn(),
  useRouter: vi.fn(),
}));

import { usePathname, useRouter } from "next/navigation";

type Listener = (event: MessageEvent<string>) => void;

class MockEventSource {
  static instances: MockEventSource[] = [];

  readonly addEventListener = vi.fn((type: string, listener: Listener) => {
    const listeners = this.listeners.get(type) ?? new Set<Listener>();
    listeners.add(listener);
    this.listeners.set(type, listeners);
  });

  readonly removeEventListener = vi.fn((type: string, listener: Listener) => {
    this.listeners.get(type)?.delete(listener);
  });

  readonly close = vi.fn();

  private readonly listeners = new Map<string, Set<Listener>>();

  constructor(readonly url: string) {
    MockEventSource.instances.push(this);
  }

  emit(type: string, init: { data?: string; lastEventId?: string } = {}) {
    const event = {
      data: init.data ?? "",
      lastEventId: init.lastEventId ?? "",
    } as MessageEvent<string>;

    for (const listener of this.listeners.get(type) ?? []) {
      listener(event);
    }
  }
}

function EventStreamProbe() {
  useEventStream();
  return null;
}

async function mountProbe(queryClient: QueryClient) {
  const container = document.createElement("div");
  const root = createRoot(container);

  await act(async () => {
    root.render(
      <QueryClientProvider client={queryClient}>
        <EventStreamProbe />
      </QueryClientProvider>,
    );
  });

  return { container, root };
}

async function unmountProbe(root: Root, container: HTMLDivElement) {
  await act(async () => {
    root.unmount();
  });
  container.remove();
}

describe("useEventStream", () => {
  const usePathnameMock = vi.mocked(usePathname);
  const useRouterMock = vi.mocked(useRouter);
  const refreshMock = vi.fn();
  const originalEventSource = globalThis.EventSource;

  beforeEach(() => {
    MockEventSource.instances = [];
    refreshMock.mockReset();
    usePathnameMock.mockReset();
    useRouterMock.mockReset();
    useRouterMock.mockReturnValue({ refresh: refreshMock } as never);
    globalThis.EventSource = MockEventSource as never;
  });

  afterEach(() => {
    globalThis.EventSource = originalEventSource;
  });

  it("invalidates the current event dashboard slice and refreshes once for event updates", async () => {
    usePathnameMock.mockReturnValue("/events/event-1");
    const queryClient = new QueryClient();
    const invalidateQueriesSpy = vi.spyOn(queryClient, "invalidateQueries");
    const { container, root } = await mountProbe(queryClient);

    expect(MockEventSource.instances).toHaveLength(1);
    expect(MockEventSource.instances[0]?.url).toBe("/api/v1/stream/events/event-1");

    await act(async () => {
      MockEventSource.instances[0]?.emit(sseEventTypes.eventVersionCreated, {
        data: JSON.stringify({ event_id: "event-1", version_no: 2 }),
        lastEventId: "evt-1",
      });
    });

    expect(invalidateQueriesSpy).toHaveBeenCalledTimes(3);
    expect(invalidateQueriesSpy).toHaveBeenNthCalledWith(1, {
      exact: true,
      queryKey: queryKeys.events.detail("event-1"),
    });
    expect(invalidateQueriesSpy).toHaveBeenNthCalledWith(2, {
      exact: true,
      queryKey: queryKeys.events.dashboard("event-1"),
    });
    expect(invalidateQueriesSpy).toHaveBeenNthCalledWith(3, {
      exact: true,
      queryKey: queryKeys.events.workbench("event-1"),
    });
    expect(refreshMock).toHaveBeenCalledTimes(1);

    await unmountProbe(root, container);
  });

  it("skips duplicate last-event ids", async () => {
    usePathnameMock.mockReturnValue("/events/event-1/workbench");
    const queryClient = new QueryClient();
    const invalidateQueriesSpy = vi.spyOn(queryClient, "invalidateQueries");
    const { container, root } = await mountProbe(queryClient);

    await act(async () => {
      MockEventSource.instances[0]?.emit(sseEventTypes.branchUpdated, {
        data: JSON.stringify({ event_id: "event-1", branch_id: "branch-1" }),
        lastEventId: "evt-branch-1",
      });
      MockEventSource.instances[0]?.emit(sseEventTypes.branchUpdated, {
        data: JSON.stringify({ event_id: "event-1", branch_id: "branch-1" }),
        lastEventId: "evt-branch-1",
      });
    });

    expect(invalidateQueriesSpy).toHaveBeenCalledTimes(1);
    expect(invalidateQueriesSpy).toHaveBeenCalledWith({
      exact: true,
      queryKey: queryKeys.events.workbench("event-1"),
    });
    expect(refreshMock).toHaveBeenCalledTimes(1);

    await unmountProbe(root, container);
  });

  it("ignores heartbeat-like operation updates without usable payload data", async () => {
    usePathnameMock.mockReturnValue("/events/event-1");
    const queryClient = new QueryClient();
    const invalidateQueriesSpy = vi.spyOn(queryClient, "invalidateQueries");
    const { container, root } = await mountProbe(queryClient);

    await act(async () => {
      MockEventSource.instances[0]?.emit(sseEventTypes.operationProgress, {
        data: ": heartbeat",
        lastEventId: "evt-heartbeat-1",
      });
    });

    expect(invalidateQueriesSpy).not.toHaveBeenCalled();
    expect(refreshMock).not.toHaveBeenCalled();

    await unmountProbe(root, container);
  });

  it("removes listeners and closes the stream on unmount", async () => {
    usePathnameMock.mockReturnValue("/events/event-1/audit");
    const queryClient = new QueryClient();
    const { container, root } = await mountProbe(queryClient);
    const stream = MockEventSource.instances[0];

    expect(stream).toBeDefined();

    await unmountProbe(root, container);

    expect(stream?.close).toHaveBeenCalledTimes(1);
    expect(stream?.removeEventListener.mock.calls.map(([eventName]) => eventName)).toEqual([
      sseEventTypes.eventVersionCreated,
      sseEventTypes.eventStateChanged,
      sseEventTypes.branchUpdated,
      sseEventTypes.adviceReviewChanged,
      sseEventTypes.operationProgress,
      sseEventTypes.operationCompleted,
    ]);
  });
});
