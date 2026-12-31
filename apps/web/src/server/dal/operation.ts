import { cache } from "react";

import { resolveServerSessionInput, type ServerSession, withSessionHeaders } from "@/server/auth/__init__";
import {
  deserializeSessionCacheKey,
  serializeSessionCacheKey,
  type SerializedSessionCacheKey,
} from "@/server/dal/session-cache-key";

type OperationResponse = {
  id: string;
  kind: string;
  target_type: string;
  target_id: string;
  workflow_id: string | null;
  status: string;
  stage: string | null;
  progress: number | null;
  error_code: string | null;
  error_message: string | null;
  compare_context: {
    event_id: string;
    branch_id: string;
    version_id: string;
  } | null;
  requested_by: string;
  created_at: string;
  updated_at: string;
};

export type OperationStatusViewModel = {
  id: string;
  kind: string;
  targetType: string;
  targetId: string;
  workflowId: string | null;
  status: string;
  stage: string | null;
  progress: number | null;
  errorCode: string | null;
  errorMessage: string | null;
  compareContext: {
    eventId: string;
    branchId: string;
    versionId: string;
  } | null;
  requestedBy: string;
  createdAt: string;
  updatedAt: string;
};

export type OperationStatusFeed = {
  operation: OperationStatusViewModel | null;
  error: string | null;
};

type GetOperationStatusOptions = {
  operationId: string;
  session?: ServerSession | null;
  fetchImpl?: typeof fetch;
  baseUrl?: string;
};

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

function normalizeOperation(payload: OperationResponse): OperationStatusViewModel {
  return {
    id: payload.id,
    kind: payload.kind,
    targetType: payload.target_type,
    targetId: payload.target_id,
    workflowId: payload.workflow_id,
    status: payload.status,
    stage: payload.stage,
    progress: payload.progress,
    errorCode: payload.error_code,
    errorMessage: payload.error_message,
    compareContext: payload.compare_context
      ? {
          eventId: payload.compare_context.event_id,
          branchId: payload.compare_context.branch_id,
          versionId: payload.compare_context.version_id,
        }
      : null,
    requestedBy: payload.requested_by,
    createdAt: payload.created_at,
    updatedAt: payload.updated_at,
  };
}

const loadOperationStatus = cache(
  async (
    operationId: string,
    sessionKey: SerializedSessionCacheKey,
    resolvedBaseUrl: string,
    fetchImpl: typeof fetch,
  ): Promise<OperationStatusFeed> => {
    const currentSession = await resolveServerSessionInput(deserializeSessionCacheKey(sessionKey));
    if (!currentSession) {
      return {
        operation: null,
        error: "Operation status is temporarily unavailable.",
      };
    }

    const url = new URL(`/api/v1/operations/${operationId}`, resolvedBaseUrl);

    try {
      const response = await fetchImpl(url.toString(), {
        cache: "no-store",
        headers: withSessionHeaders(currentSession, {
          Accept: "application/json",
        }),
      });

      if (!response.ok) {
        return {
          operation: null,
          error: "Operation status is temporarily unavailable.",
        };
      }

      const payload = (await response.json()) as OperationResponse;
      return {
        operation: normalizeOperation(payload),
        error: null,
      };
    } catch {
      return {
        operation: null,
        error: "Operation status is temporarily unavailable.",
      };
    }
  },
);

export async function getOperationStatus({
  operationId,
  session,
  fetchImpl = fetch,
  baseUrl,
}: GetOperationStatusOptions): Promise<OperationStatusFeed> {
  return loadOperationStatus(
    operationId,
    serializeSessionCacheKey(session),
    resolveApiBaseUrl(baseUrl),
    fetchImpl,
  );
}
