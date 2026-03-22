import { randomUUID } from "node:crypto";

import { resolveServerSessionInput, type ServerSession, withSessionHeaders } from "@/server/auth/__init__";

export type CreateEventInput = {
  title: string;
  kind: string;
  manualHypothesis?: string;
  session?: ServerSession | null;
  fetchImpl?: typeof fetch;
  uuidFactory?: () => string;
  baseUrl?: string;
};

export type CreateEventResult = {
  eventId: string | null;
  operationId: string | null;
  error: string | null;
};

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

export async function createEvent({
  title,
  kind,
  manualHypothesis,
  session,
  fetchImpl = fetch,
  uuidFactory = randomUUID,
  baseUrl,
}: CreateEventInput): Promise<CreateEventResult> {
  const currentSession = await resolveServerSessionInput(session);
  if (!currentSession) {
    return {
      eventId: null,
      operationId: null,
      error: "Unable to create the event right now.",
    };
  }

  const idempotencyKey = uuidFactory();
  const placeholderEvidenceId = uuidFactory();

  try {
    const response = await fetchImpl(new URL("/api/v1/events", resolveApiBaseUrl(baseUrl)).toString(), {
      method: "POST",
      headers: {
        ...withSessionHeaders(currentSession, {
          Accept: "application/json",
        }),
        "Content-Type": "application/json",
        "Idempotency-Key": idempotencyKey,
      },
      body: JSON.stringify({
        title,
        kind,
        initial_evidence_ids: [placeholderEvidenceId],
        manual_hypothesis: manualHypothesis || null,
      }),
    });

    if (!response.ok) {
      return {
        eventId: null,
        operationId: null,
        error: "Unable to create the event right now.",
      };
    }

    const payload = (await response.json()) as {
      event_id?: string | null;
      operation_id?: string | null;
    };
    return {
      eventId: payload.event_id ?? null,
      operationId: payload.operation_id ?? null,
      error:
        payload.event_id && payload.operation_id ? null : "Unable to create the event right now.",
    };
  } catch {
    return {
      eventId: null,
      operationId: null,
      error: "Unable to create the event right now.",
    };
  }
}
