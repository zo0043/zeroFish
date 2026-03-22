import { useEffect, useMemo, useRef } from "react";
import { useQueryClient } from "@tanstack/react-query";

import { queryKeys } from "@/lib/query-keys";
import { type P0SseEventType, SSE_INVALIDATION_TARGETS } from "@/lib/sse/events";
import type { ServerSession } from "@/server/auth/__init__";

type JsonRecord = Record<string, unknown>;

type SseEnvelope = {
  data: JsonRecord;
  event: string;
  id: string | null;
};

type UseSseStreamOptions = {
  enabled?: boolean;
  endpoint: string | null;
  fetchImpl?: typeof fetch;
  onMessage: (message: SseEnvelope) => void;
  reconnectDelayMs?: number;
  session?: ServerSession | null;
};

export type UseEventStreamOptions = {
  enabled?: boolean;
  eventId: string | null;
  fetchImpl?: typeof fetch;
  reconnectDelayMs?: number;
  session?: ServerSession | null;
};

const DEFAULT_RECONNECT_DELAY_MS = 1_000;
const MAX_TRACKED_EVENT_IDS = 128;

export function useEventStream({
  enabled = true,
  eventId,
  fetchImpl = fetch,
  reconnectDelayMs = DEFAULT_RECONNECT_DELAY_MS,
  session,
}: UseEventStreamOptions) {
  const queryClient = useQueryClient();

  useSseStream({
    enabled,
    endpoint: eventId ? `/api/v1/stream/events/${eventId}` : null,
    fetchImpl,
    onMessage: (message) => {
      if (!isEventRefreshType(message.event)) {
        return;
      }

      const targetEventId = resolveIdField(message.data.event_id) ?? eventId;
      if (!targetEventId || targetEventId !== eventId) {
        return;
      }

      for (const target of SSE_INVALIDATION_TARGETS[message.event]) {
        if (target === "eventDashboard") {
          void queryClient.invalidateQueries({ queryKey: queryKeys.eventDashboard(targetEventId) });
          continue;
        }

        if (target === "eventWorkbench") {
          void queryClient.invalidateQueries({ queryKey: queryKeys.eventWorkbench(targetEventId) });
          continue;
        }

        if (target === "eventAdviceSummary") {
          void queryClient.invalidateQueries({ queryKey: queryKeys.eventAdviceSummary(targetEventId) });
          continue;
        }

        if (target === "eventExperimentCompare") {
          void queryClient.invalidateQueries({ queryKey: queryKeys.eventExperimentComparePrefix(targetEventId) });
        }
      }
    },
    reconnectDelayMs,
    session,
  });
}

export function useSseStream({
  enabled = true,
  endpoint,
  fetchImpl = fetch,
  onMessage,
  reconnectDelayMs = DEFAULT_RECONNECT_DELAY_MS,
  session,
}: UseSseStreamOptions) {
  const resolvedSession = session ?? null;
  const onMessageRef = useRef(onMessage);
  const lastEventIdRef = useRef<string | null>(null);
  const seenEventIdsRef = useRef<string[]>([]);
  const seenEventIdSetRef = useRef(new Set<string>());

  onMessageRef.current = onMessage;

  const requestUrl = useMemo(() => {
    if (!endpoint) {
      return null;
    }

    return new URL(endpoint, resolveApiBaseUrl()).toString();
  }, [endpoint]);

  useEffect(() => {
    if (!enabled || !requestUrl || !resolvedSession) {
      return undefined;
    }

    const abortController = new AbortController();

    const run = async () => {
      while (!abortController.signal.aborted) {
        try {
          const response = await fetchImpl(requestUrl, {
            cache: "no-store",
            credentials: "include",
            headers: buildSseHeaders(resolvedSession, lastEventIdRef.current),
            signal: abortController.signal,
          });

          if (!response.ok || !response.body) {
            throw new Error(`Unexpected SSE response: ${response.status}`);
          }

          await consumeSseResponse(response, {
            onEvent: (message) => {
              if (abortController.signal.aborted) {
                return;
              }

              if (message.id && hasSeenEventId(message.id, seenEventIdSetRef.current)) {
                lastEventIdRef.current = message.id;
                return;
              }

              if (message.id) {
                rememberEventId(message.id, seenEventIdsRef.current, seenEventIdSetRef.current);
                lastEventIdRef.current = message.id;
              }

              onMessageRef.current(message);
            },
            signal: abortController.signal,
          });
        } catch {
          if (abortController.signal.aborted) {
            return;
          }
        }

        await sleep(reconnectDelayMs, abortController.signal);
      }
    };

    void run();

    return () => {
      abortController.abort();
    };
  }, [enabled, fetchImpl, reconnectDelayMs, requestUrl, resolvedSession]);
}

function buildSseHeaders(session: ServerSession, lastEventId: string | null): Record<string, string> {
  return {
    Accept: "text/event-stream",
    ...(session.bearerToken ? { Authorization: `Bearer ${session.bearerToken}` } : {}),
    ...(lastEventId ? { "Last-Event-ID": lastEventId } : {}),
  };
}

async function consumeSseResponse(
  response: Response,
  { onEvent, signal }: { onEvent: (message: SseEnvelope) => void; signal: AbortSignal },
) {
  const reader = response.body?.getReader();
  if (!reader) {
    return;
  }

  const decoder = new TextDecoder();
  let buffer = "";

  while (!signal.aborted) {
    const { done, value } = await reader.read();
    if (done) {
      buffer += decoder.decode();
      break;
    }

    buffer += decoder.decode(value, { stream: true });
    buffer = flushSseChunks(buffer, onEvent);
  }

  flushSseChunks(buffer, onEvent);
}

function flushSseChunks(buffer: string, onEvent: (message: SseEnvelope) => void) {
  let nextBuffer = buffer;
  let boundaryIndex = findEventBoundary(nextBuffer);

  while (boundaryIndex >= 0) {
    const rawChunk = nextBuffer.slice(0, boundaryIndex);
    nextBuffer = nextBuffer.slice(boundaryIndex + resolveBoundaryLength(nextBuffer, boundaryIndex));

    const parsed = parseSseChunk(rawChunk);
    if (parsed) {
      onEvent(parsed);
    }

    boundaryIndex = findEventBoundary(nextBuffer);
  }

  return nextBuffer;
}

function findEventBoundary(buffer: string) {
  const unixBoundary = buffer.indexOf("\n\n");
  const windowsBoundary = buffer.indexOf("\r\n\r\n");

  if (unixBoundary < 0) {
    return windowsBoundary;
  }

  if (windowsBoundary < 0) {
    return unixBoundary;
  }

  return Math.min(unixBoundary, windowsBoundary);
}

function resolveBoundaryLength(buffer: string, boundaryIndex: number) {
  return buffer.startsWith("\r\n\r\n", boundaryIndex) ? 4 : 2;
}

function parseSseChunk(chunk: string): SseEnvelope | null {
  const lines = chunk.split(/\r?\n/);
  let event: string | null = null;
  let id: string | null = null;
  const dataLines: string[] = [];

  for (const line of lines) {
    if (line.length === 0 || line.startsWith(":")) {
      continue;
    }

    if (line.startsWith("event:")) {
      event = line.slice("event:".length).trim();
      continue;
    }

    if (line.startsWith("id:")) {
      id = line.slice("id:".length).trim();
      continue;
    }

    if (line.startsWith("data:")) {
      dataLines.push(line.slice("data:".length).trim());
    }
  }

  if (!event || dataLines.length === 0) {
    return null;
  }

  try {
    return {
      data: JSON.parse(dataLines.join("\n")) as JsonRecord,
      event,
      id,
    };
  } catch {
    return null;
  }
}

function rememberEventId(eventId: string, eventIds: string[], eventIdSet: Set<string>) {
  eventIds.push(eventId);
  eventIdSet.add(eventId);

  if (eventIds.length > MAX_TRACKED_EVENT_IDS) {
    const removedId = eventIds.shift();
    if (removedId) {
      eventIdSet.delete(removedId);
    }
  }
}

function hasSeenEventId(eventId: string, eventIdSet: Set<string>) {
  return eventIdSet.has(eventId);
}

function isEventRefreshType(eventType: string): eventType is Extract<P0SseEventType, EventRefreshType> {
  return EVENT_REFRESH_TYPES.has(eventType as EventRefreshType);
}

function resolveApiBaseUrl() {
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

function resolveIdField(value: unknown) {
  return typeof value === "string" && value.length > 0 ? value : null;
}

function sleep(durationMs: number, signal: AbortSignal) {
  return new Promise<void>((resolve) => {
    if (signal.aborted) {
      resolve();
      return;
    }

    const timeout = window.setTimeout(() => {
      signal.removeEventListener("abort", onAbort);
      resolve();
    }, durationMs);

    const onAbort = () => {
      window.clearTimeout(timeout);
      resolve();
    };

    signal.addEventListener("abort", onAbort, { once: true });
  });
}

type EventRefreshType =
  | "advice.review.changed"
  | "branch.updated"
  | "event.status.changed"
  | "event.version.created";

const EVENT_REFRESH_TYPES = new Set<EventRefreshType>([
  "advice.review.changed",
  "branch.updated",
  "event.status.changed",
  "event.version.created",
]);
