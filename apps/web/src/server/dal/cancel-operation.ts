import { resolveServerSessionInput, type ServerSession, withSessionHeaders } from "@/server/auth/__init__";

export type CancelOperationResult = {
  operationId: string | null;
  eventId: string | null;
  status: string | null;
  error: string | null;
};

type CancelOperationOptions = {
  operationId: string;
  session?: ServerSession | null;
  fetchImpl?: typeof fetch;
  baseUrl?: string;
};

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

export async function cancelOperation({
  operationId,
  session,
  fetchImpl = fetch,
  baseUrl,
}: CancelOperationOptions): Promise<CancelOperationResult> {
  const currentSession = await resolveServerSessionInput(session);
  if (!currentSession) {
    return {
      operationId: null,
      eventId: null,
      status: null,
      error: "Unable to cancel the operation right now.",
    };
  }

  const url = new URL(`/api/v1/operations/${operationId}/cancel`, resolveApiBaseUrl(baseUrl));

  try {
    const response = await fetchImpl(url.toString(), {
      method: "POST",
      headers: withSessionHeaders(currentSession, {
        Accept: "application/json",
      }),
    });

    if (!response.ok) {
      return {
        operationId: null,
        eventId: null,
        status: null,
        error: "Unable to cancel the operation right now.",
      };
    }

    const payload = (await response.json()) as {
      operation_id?: string | null;
      event_id?: string | null;
      status?: string | null;
    };

    return {
      operationId: payload.operation_id ?? null,
      eventId: payload.event_id ?? null,
      status: payload.status ?? null,
      error: payload.operation_id ? null : "Unable to cancel the operation right now.",
    };
  } catch {
    return {
      operationId: null,
      eventId: null,
      status: null,
      error: "Unable to cancel the operation right now.",
    };
  }
}
