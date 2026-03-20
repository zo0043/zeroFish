import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React, { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { queryKeys } from "@/lib/query-keys";
import { sseEventTypes } from "@/lib/sse/events";

import { useOperationStream } from "./use-operation-stream";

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

function OperationStreamProbe() {
  useOperationStream();
  return null;
}

async function mountProbe(queryClient: QueryClient) {
  const container = document.createElement("div");
  const root = createRoot(container);

  await act(async () => {
    root.render(
      <QueryClientProvider client={queryClient}>
        <OperationStreamProbe />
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

describe("useOperationStream", () => {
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

  it("invalidates operation and related event slices for completion updates", async () => {
    usePathnameMock.mockReturnValue("/operations/op-1");
    const queryClient = new QueryClient();
    const invalidateQueriesSpy = vi.spyOn(queryClient, "invalidateQueries");
    const { container, root } = await mountProbe(queryClient);

    expect(MockEventSource.instances).toHaveLength(1);
    expect(MockEventSource.instances[0]?.url).toBe("/api/v1/stream/operations/op-1");

    await act(async () => {
      MockEventSource.instances[0]?.emit(sseEventTypes.operationCompleted, {
        data: JSON.stringify({ operation_id: "op-1", event_id: "event-1", status: "succeeded" }),
        lastEventId: "op-msg-1",
      });
    });

    expect(invalidateQueriesSpy).toHaveBeenCalledTimes(3);
    expect(invalidateQueriesSpy).toHaveBeenNthCalledWith(1, {
      exact: true,
      queryKey: queryKeys.operations.detail("op-1"),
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

  it("skips duplicate operation messages by last-event id", async () => {
    usePathnameMock.mockReturnValue("/operations/op-1");
    const queryClient = new QueryClient();
    const invalidateQueriesSpy = vi.spyOn(queryClient, "invalidateQueries");
    const { container, root } = await mountProbe(queryClient);

    await act(async () => {
      MockEventSource.instances[0]?.emit(sseEventTypes.operationProgress, {
        data: JSON.stringify({ operation_id: "op-1", progress: 40, stage: "replay_started" }),
        lastEventId: "op-msg-2",
      });
      MockEventSource.instances[0]?.emit(sseEventTypes.operationProgress, {
        data: JSON.stringify({ operation_id: "op-1", progress: 40, stage: "replay_started" }),
        lastEventId: "op-msg-2",
      });
    });

    expect(invalidateQueriesSpy).toHaveBeenCalledTimes(1);
    expect(invalidateQueriesSpy).toHaveBeenCalledWith({
      exact: true,
      queryKey: queryKeys.operations.detail("op-1"),
    });
    expect(refreshMock).toHaveBeenCalledTimes(1);

    await unmountProbe(root, container);
  });

  it("removes listeners and closes the stream on unmount", async () => {
    usePathnameMock.mockReturnValue("/operations/op-1");
    const queryClient = new QueryClient();
    const { container, root } = await mountProbe(queryClient);
    const stream = MockEventSource.instances[0];

    expect(stream).toBeDefined();

    await unmountProbe(root, container);

    expect(stream?.close).toHaveBeenCalledTimes(1);
    expect(stream?.removeEventListener.mock.calls.map(([eventName]) => eventName)).toEqual([
      sseEventTypes.operationProgress,
      sseEventTypes.operationCompleted,
    ]);
  });
});
