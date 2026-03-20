"use client";

import { useQueryClient } from "@tanstack/react-query";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useRef } from "react";

import { queryKeys } from "@/lib/query-keys";
import { sseEventTypes, sseInvalidationTargets, type SseEventType } from "@/lib/sse/events";

type EventRouteMatch = {
  eventId: string;
  refreshTargets: readonly string[];
};

type InvalidationKey =
  | ReturnType<typeof queryKeys.events.detail>
  | ReturnType<typeof queryKeys.events.dashboard>
  | ReturnType<typeof queryKeys.events.workbench>
  | ReturnType<typeof queryKeys.events.audit>
  | ReturnType<typeof queryKeys.operations.detail>;

const eventStreamTypes = [
  sseEventTypes.eventVersionCreated,
  sseEventTypes.eventStateChanged,
  sseEventTypes.branchUpdated,
  sseEventTypes.adviceReviewChanged,
  sseEventTypes.operationProgress,
  sseEventTypes.operationCompleted,
] as const satisfies readonly SseEventType[];

function matchEventRoute(pathname: string | null): EventRouteMatch | null {
  if (!pathname) {
    return null;
  }

  const workbenchMatch = pathname.match(/^\/events\/([^/]+)\/workbench\/?$/);

  if (workbenchMatch) {
    return {
      eventId: decodeURIComponent(workbenchMatch[1] ?? ""),
      refreshTargets: ["events.workbench"],
    };
  }

  const auditMatch = pathname.match(/^\/events\/([^/]+)\/audit\/?$/);

  if (auditMatch) {
    return {
      eventId: decodeURIComponent(auditMatch[1] ?? ""),
      refreshTargets: ["events.audit"],
    };
  }

  const detailMatch = pathname.match(/^\/events\/([^/]+)\/?$/);

  if (!detailMatch || detailMatch[1] === "new") {
    return null;
  }

  return {
    eventId: decodeURIComponent(detailMatch[1] ?? ""),
    refreshTargets: ["events.detail", "events.dashboard"],
  };
}

function parseSseData(data: string): Record<string, unknown> | null {
  const trimmed = data.trim();

  if (!trimmed || trimmed.startsWith(":")) {
    return null;
  }

  try {
    const parsed = JSON.parse(trimmed);
    return parsed && typeof parsed === "object" ? (parsed as Record<string, unknown>) : null;
  } catch {
    return null;
  }
}

function getStringField(payload: Record<string, unknown> | null, key: string) {
  const value = payload?.[key];

  return typeof value === "string" && value.length > 0 ? value : null;
}

function buildInvalidationKeys(eventType: SseEventType, eventId: string, payload: Record<string, unknown> | null) {
  const targets = sseInvalidationTargets[eventType];
  const operationId = getStringField(payload, "operation_id");
  const invalidationKeys: InvalidationKey[] = [];

  for (const target of targets) {
    switch (target) {
      case "events.detail":
        invalidationKeys.push(queryKeys.events.detail(eventId));
        break;
      case "events.dashboard":
        invalidationKeys.push(queryKeys.events.dashboard(eventId));
        break;
      case "events.workbench":
        invalidationKeys.push(queryKeys.events.workbench(eventId));
        break;
      case "events.audit":
        invalidationKeys.push(queryKeys.events.audit(eventId));
        break;
      case "operations.detail":
        if (operationId) {
          invalidationKeys.push(queryKeys.operations.detail(operationId));
        }
        break;
      default:
        break;
    }
  }

  return invalidationKeys;
}

export function useEventStream() {
  const pathname = usePathname();
  const queryClient = useQueryClient();
  const router = useRouter();
  const lastEventIdRef = useRef<string | null>(null);
  const routeMatch = useMemo(() => matchEventRoute(pathname), [pathname]);

  useEffect(() => {
    if (!routeMatch || typeof EventSource === "undefined") {
      return;
    }

    lastEventIdRef.current = null;

    const stream = new EventSource(`/api/v1/stream/events/${routeMatch.eventId}`);
    const listeners = eventStreamTypes.map((eventType) => {
      const listener = (event: MessageEvent<string>) => {
        if (event.lastEventId && event.lastEventId === lastEventIdRef.current) {
          return;
        }

        if (event.lastEventId) {
          lastEventIdRef.current = event.lastEventId;
        }

        const payload = parseSseData(event.data);
        const invalidationKeys = buildInvalidationKeys(eventType, routeMatch.eventId, payload);

        if (invalidationKeys.length === 0) {
          return;
        }

        for (const queryKey of invalidationKeys) {
          void queryClient.invalidateQueries({ exact: true, queryKey: queryKey as readonly unknown[] });
        }

        if (sseInvalidationTargets[eventType].some((target) => routeMatch.refreshTargets.includes(target))) {
          router.refresh();
        }
      };

      stream.addEventListener(eventType, listener as EventListener);
      return [eventType, listener] as const;
    });

    return () => {
      for (const [eventType, listener] of listeners) {
        stream.removeEventListener(eventType, listener as EventListener);
      }

      stream.close();
    };
  }, [queryClient, routeMatch, router]);
}
