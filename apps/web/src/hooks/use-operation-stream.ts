"use client";

import { useQueryClient } from "@tanstack/react-query";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useRef } from "react";

import { queryKeys } from "@/lib/query-keys";
import { sseEventTypes, sseInvalidationTargets } from "@/lib/sse/events";

type OperationRouteMatch = {
  operationId: string;
  refreshTargets: readonly string[];
};

function matchOperationRoute(pathname: string | null): OperationRouteMatch | null {
  if (!pathname) {
    return null;
  }

  const match = pathname.match(/^\/operations\/([^/]+)\/?$/);

  if (!match) {
    return null;
  }

  return {
    operationId: decodeURIComponent(match[1] ?? ""),
    refreshTargets: ["operations.detail"],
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

export function useOperationStream() {
  const pathname = usePathname();
  const queryClient = useQueryClient();
  const router = useRouter();
  const lastEventIdRef = useRef<string | null>(null);
  const routeMatch = useMemo(() => matchOperationRoute(pathname), [pathname]);

  useEffect(() => {
    if (!routeMatch || typeof EventSource === "undefined") {
      return;
    }

    lastEventIdRef.current = null;

    const stream = new EventSource(`/api/v1/stream/operations/${routeMatch.operationId}`);
    const progressListener = (event: MessageEvent<string>) => {
      if (event.lastEventId && event.lastEventId === lastEventIdRef.current) {
        return;
      }

      if (event.lastEventId) {
        lastEventIdRef.current = event.lastEventId;
      }

      void queryClient.invalidateQueries({
        exact: true,
        queryKey: queryKeys.operations.detail(routeMatch.operationId),
      });

      if (sseInvalidationTargets[sseEventTypes.operationProgress].some((target) => routeMatch.refreshTargets.includes(target))) {
        router.refresh();
      }
    };
    const completedListener = (event: MessageEvent<string>) => {
      if (event.lastEventId && event.lastEventId === lastEventIdRef.current) {
        return;
      }

      if (event.lastEventId) {
        lastEventIdRef.current = event.lastEventId;
      }

      const payload = parseSseData(event.data);
      const eventId = getStringField(payload, "event_id");

      void queryClient.invalidateQueries({
        exact: true,
        queryKey: queryKeys.operations.detail(routeMatch.operationId),
      });

      if (eventId) {
        void queryClient.invalidateQueries({
          exact: true,
          queryKey: queryKeys.events.dashboard(eventId),
        });
        void queryClient.invalidateQueries({
          exact: true,
          queryKey: queryKeys.events.workbench(eventId),
        });
      }

      if (sseInvalidationTargets[sseEventTypes.operationCompleted].some((target) => routeMatch.refreshTargets.includes(target))) {
        router.refresh();
      }
    };

    stream.addEventListener(sseEventTypes.operationProgress, progressListener as EventListener);
    stream.addEventListener(sseEventTypes.operationCompleted, completedListener as EventListener);

    return () => {
      stream.removeEventListener(sseEventTypes.operationProgress, progressListener as EventListener);
      stream.removeEventListener(sseEventTypes.operationCompleted, completedListener as EventListener);
      stream.close();
    };
  }, [queryClient, routeMatch, router]);
}
