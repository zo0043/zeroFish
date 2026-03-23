import { randomUUID } from "node:crypto";

import { resolveServerSessionInput, type ServerSession, withSessionHeaders } from "@/server/auth/__init__";

export type CreateExperimentInput = {
  eventId: string;
  versionId: string;
  primaryBranchId: string;
  name: string;
  branchProbability?: number | null;
  session?: ServerSession | null;
  fetchImpl?: typeof fetch;
  uuidFactory?: () => string;
  baseUrl?: string;
};

export type CreateExperimentResult = {
  eventId: string | null;
  operationId: string | null;
  error: string | null;
};

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

export async function createExperiment({
  eventId,
  versionId,
  primaryBranchId,
  name,
  branchProbability,
  session,
  fetchImpl = fetch,
  uuidFactory = randomUUID,
  baseUrl,
}: CreateExperimentInput): Promise<CreateExperimentResult> {
  const currentSession = await resolveServerSessionInput(session);
  if (!currentSession) {
    return { eventId: null, operationId: null, error: "Unable to launch the experiment right now." };
  }

  const payload: Record<string, unknown> = {
    base_version_id: versionId,
    name,
  };

  if (branchProbability !== undefined && branchProbability !== null) {
    payload.branch_probability_overrides = [
      {
        branch_id: primaryBranchId,
        probability: branchProbability,
      },
    ];
  }

  try {
    const response = await fetchImpl(new URL(`/api/v1/events/${eventId}/experiments`, resolveApiBaseUrl(baseUrl)).toString(), {
      method: "POST",
      headers: {
        ...withSessionHeaders(currentSession, {
          Accept: "application/json",
        }),
        "Content-Type": "application/json",
        "Idempotency-Key": uuidFactory(),
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      return { eventId: null, operationId: null, error: "Unable to launch the experiment right now." };
    }

    const body = (await response.json()) as { event_id?: string | null; operation_id?: string | null };
    return {
      eventId: body.event_id ?? null,
      operationId: body.operation_id ?? null,
      error: body.event_id && body.operation_id ? null : "Unable to launch the experiment right now.",
    };
  } catch {
    return { eventId: null, operationId: null, error: "Unable to launch the experiment right now." };
  }
}
