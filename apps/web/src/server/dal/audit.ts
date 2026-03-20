type EventAuditResponse = {
  items: Array<{
    id: string;
    action: string;
    actor_type: string;
    actor_id?: string | null;
    target_type?: string | null;
    target_id?: string | null;
    metadata?: Record<string, unknown> | null;
    created_at: string;
  }>;
  meta: {
    has_more: boolean;
    next_cursor?: string | null;
  };
};

export type EventAuditEntryViewModel = {
  id: string;
  action: string;
  actorType: string;
  actorId: string | null;
  targetType: string | null;
  targetId: string | null;
  metadata: Array<{
    key: string;
    value: string;
  }>;
  createdAt: string;
};

export type EventAuditViewModel = {
  items: EventAuditEntryViewModel[];
  page: {
    hasMore: boolean;
    nextCursor: string | null;
  };
};

export type EventAuditFeed = {
  audit: EventAuditViewModel | null;
  error: string | null;
};

type GetEventAuditOptions = {
  eventId: string;
  fetchImpl?: typeof fetch;
  baseUrl?: string;
};

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

function formatMetadataValue(value: unknown) {
  if (typeof value === "string") {
    return value;
  }

  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }

  if (value === null || value === undefined) {
    return "null";
  }

  return JSON.stringify(value);
}

function normalizeAudit(payload: EventAuditResponse): EventAuditViewModel {
  return {
    items: payload.items.map((item) => ({
      id: item.id,
      action: item.action,
      actorType: item.actor_type,
      actorId: item.actor_id ?? null,
      targetType: item.target_type ?? null,
      targetId: item.target_id ?? null,
      metadata: Object.entries(item.metadata ?? {}).map(([key, value]) => ({
        key,
        value: formatMetadataValue(value),
      })),
      createdAt: item.created_at,
    })),
    page: {
      hasMore: payload.meta.has_more,
      nextCursor: payload.meta.next_cursor ?? null,
    },
  };
}

export async function getEventAudit({
  eventId,
  fetchImpl = fetch,
  baseUrl,
}: GetEventAuditOptions): Promise<EventAuditFeed> {
  const url = new URL(`/api/v1/events/${eventId}/audit`, resolveApiBaseUrl(baseUrl));

  try {
    const response = await fetchImpl(url.toString(), {
      cache: "no-store",
      headers: {
        Accept: "application/json",
      },
    });

    if (!response.ok) {
      return {
        audit: null,
        error: "Event audit is temporarily unavailable.",
      };
    }

    const payload = (await response.json()) as EventAuditResponse;
    return {
      audit: normalizeAudit(payload),
      error: null,
    };
  } catch {
    return {
      audit: null,
      error: "Event audit is temporarily unavailable.",
    };
  }
}
