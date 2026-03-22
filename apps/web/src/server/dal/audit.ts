import { canViewAudit, resolveServerSessionInput, type ServerSession, withSessionHeaders } from "@/server/auth/__init__";

type AuditLogEntryResponse = {
  id: string;
  action: string;
  actor_type: string;
  actor_id?: string | null;
  target_type?: string | null;
  target_id?: string | null;
  metadata?: Record<string, unknown>;
  created_at: string;
};

type AuditLogListResponse = {
  items: AuditLogEntryResponse[];
  meta?: {
    next_cursor?: string | null;
    has_more?: boolean | null;
  };
};

export type EventAuditEntryViewModel = {
  id: string;
  action: string;
  actorType: string;
  actorId: string | null;
  targetType: string | null;
  targetId: string | null;
  reason: string | null;
  correlationId: string | null;
  operationId: string | null;
  workspaceId: string | null;
  createdAt: string;
  metadata: Array<{
    key: string;
    value: string;
  }>;
};

export type EventAuditViewModel = {
  eventId: string;
  entries: EventAuditEntryViewModel[];
  versionReferences: Array<{
    key: string;
    value: string;
  }>;
  hasMore: boolean;
  nextCursor: string | null;
};

export type EventAuditFeed = {
  audit: EventAuditViewModel | null;
  error: string | null;
};

type GetEventAuditOptions = {
  eventId: string;
  session?: ServerSession | null;
  fetchImpl?: typeof fetch;
  baseUrl?: string;
};

const AUDIT_UNAVAILABLE_MESSAGE = "Event audit is temporarily unavailable.";
const VERSION_REFERENCE_KEYS = new Set(["event_version_id", "version_id", "base_version_id", "latest_version_id"]);

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

function normalizeMetadataEntries(metadata: Record<string, unknown> | undefined): Array<{ key: string; value: string }> {
  if (!metadata || typeof metadata !== "object") {
    return [];
  }

  return Object.entries(metadata).flatMap(([key, value]) => {
    if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
      return [{ key, value: String(value) }];
    }

    return [];
  });
}

function findMetadataValue(entries: Array<{ key: string; value: string }>, key: string): string | null {
  return entries.find((entry) => entry.key === key)?.value ?? null;
}

function normalizeAuditEntry(entry: AuditLogEntryResponse): EventAuditEntryViewModel {
  const metadata = normalizeMetadataEntries(entry.metadata);

  return {
    id: entry.id,
    action: entry.action,
    actorType: entry.actor_type,
    actorId: entry.actor_id ?? null,
    targetType: entry.target_type ?? null,
    targetId: entry.target_id ?? null,
    reason: findMetadataValue(metadata, "reason"),
    correlationId: findMetadataValue(metadata, "correlation_id"),
    operationId: findMetadataValue(metadata, "operation_id"),
    workspaceId: findMetadataValue(metadata, "workspace_id"),
    createdAt: entry.created_at,
    metadata,
  };
}

function collectVersionReferences(entries: EventAuditEntryViewModel[]) {
  const seen = new Set<string>();
  const references: Array<{ key: string; value: string }> = [];

  for (const entry of entries) {
    for (const metadataEntry of entry.metadata) {
      if (!VERSION_REFERENCE_KEYS.has(metadataEntry.key)) {
        continue;
      }

      const token = `${metadataEntry.key}:${metadataEntry.value}`;
      if (seen.has(token)) {
        continue;
      }

      seen.add(token);
      references.push(metadataEntry);
    }
  }

  return references;
}

export async function getEventAudit({
  eventId,
  session,
  fetchImpl = fetch,
  baseUrl,
}: GetEventAuditOptions): Promise<EventAuditFeed> {
  const currentSession = await resolveServerSessionInput(session);
  if (!currentSession || !canViewAudit(currentSession)) {
    return {
      audit: null,
      error: AUDIT_UNAVAILABLE_MESSAGE,
    };
  }

  const url = new URL(`/api/v1/events/${eventId}/audit`, resolveApiBaseUrl(baseUrl));

  try {
    const response = await fetchImpl(url.toString(), {
      cache: "no-store",
      headers: withSessionHeaders(currentSession, {
        Accept: "application/json",
      }),
    });

    if (!response.ok) {
      return {
        audit: null,
        error: AUDIT_UNAVAILABLE_MESSAGE,
      };
    }

    const payload = (await response.json()) as AuditLogListResponse;
    const entries = payload.items.map(normalizeAuditEntry);

    return {
      audit: {
        eventId,
        entries,
        versionReferences: collectVersionReferences(entries),
        hasMore: payload.meta?.has_more ?? false,
        nextCursor: payload.meta?.next_cursor ?? null,
      },
      error: null,
    };
  } catch {
    return {
      audit: null,
      error: AUDIT_UNAVAILABLE_MESSAGE,
    };
  }
}
