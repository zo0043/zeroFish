import { useRef } from "react";
import { useQueryClient } from "@tanstack/react-query";

import { queryKeys } from "@/lib/query-keys";
import type { ServerSession } from "@/server/auth/__init__";
import type { OperationStatusViewModel } from "@/server/dal/operation";

import { useSseStream } from "./use-event-stream";

type UseOperationStreamOptions = {
  enabled?: boolean;
  fetchImpl?: typeof fetch;
  operationId: string | null;
  reconnectDelayMs?: number;
  session?: ServerSession | null;
};

type OperationProgressPayload = {
  error_code?: unknown;
  error_message?: unknown;
  event_id?: unknown;
  operation_id?: unknown;
  progress?: unknown;
  stage?: unknown;
  status?: unknown;
  updated_at?: unknown;
};

const TERMINAL_OPERATION_STATUSES = new Set(["cancelled", "failed", "succeeded"]);

export function useOperationStream({
  enabled = true,
  fetchImpl = fetch,
  operationId,
  reconnectDelayMs,
  session,
}: UseOperationStreamOptions) {
  const queryClient = useQueryClient();
  const terminalStateReachedRef = useRef(false);

  useSseStream({
    enabled,
    endpoint: operationId ? `/api/v1/stream/operations/${operationId}` : null,
    fetchImpl,
    onMessage: (message) => {
      if (message.event !== "operation.progress" && message.event !== "operation.completed") {
        return;
      }

      const payload = message.data as OperationProgressPayload;
      const targetOperationId = asString(payload.operation_id) ?? operationId;
      if (!targetOperationId || targetOperationId !== operationId) {
        return;
      }

      const status = asString(payload.status);
      const isTerminalEvent = message.event === "operation.completed" || isTerminalStatus(status);
      if (terminalStateReachedRef.current && !isTerminalEvent) {
        return;
      }

      queryClient.setQueryData<OperationStatusViewModel | undefined>(
        queryKeys.operationStatus(targetOperationId),
        (current) => mergeOperationSnapshot(current, payload),
      );

      if (!isTerminalEvent) {
        return;
      }

      terminalStateReachedRef.current = true;
      void queryClient.invalidateQueries({ queryKey: queryKeys.operationStatus(targetOperationId) });

      const eventId = asString(payload.event_id);
      if (!eventId) {
        return;
      }

      void queryClient.invalidateQueries({ queryKey: queryKeys.eventDashboard(eventId) });
      void queryClient.invalidateQueries({ queryKey: queryKeys.eventWorkbench(eventId) });
      void queryClient.invalidateQueries({ queryKey: queryKeys.eventExperimentComparePrefix(eventId) });
    },
    reconnectDelayMs,
    session,
  });
}

function mergeOperationSnapshot(
  current: OperationStatusViewModel | undefined,
  payload: OperationProgressPayload,
): OperationStatusViewModel | undefined {
  if (!current) {
    return current;
  }

  return {
    ...current,
    errorCode: asString(payload.error_code) ?? current.errorCode,
    errorMessage: asString(payload.error_message) ?? current.errorMessage,
    progress: asNumber(payload.progress) ?? current.progress,
    stage: asString(payload.stage) ?? current.stage,
    status: asString(payload.status) ?? current.status,
    updatedAt: asString(payload.updated_at) ?? current.updatedAt,
  };
}

function asNumber(value: unknown) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function asString(value: unknown) {
  return typeof value === "string" && value.length > 0 ? value : null;
}

function isTerminalStatus(status: string | null) {
  return status ? TERMINAL_OPERATION_STATUSES.has(status) : false;
}
