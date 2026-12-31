import type { ServerSession } from "@/server/auth/__init__";

export type SerializedSessionCacheKey = string | null | undefined;

export function serializeSessionCacheKey(session: ServerSession | null | undefined): SerializedSessionCacheKey {
  if (session === undefined) {
    return undefined;
  }

  if (session === null) {
    return null;
  }

  const sortedAttributes = Object.fromEntries(
    Object.entries(session.attributes).sort(([a], [b]) => a.localeCompare(b)),
  );

  return JSON.stringify({
    userId: session.userId,
    workspaceId: session.workspaceId,
    roles: session.roles,
    attributes: sortedAttributes,
    bearerToken: session.bearerToken,
  });
}

export function deserializeSessionCacheKey(key: SerializedSessionCacheKey): ServerSession | null | undefined {
  if (key === undefined) {
    return undefined;
  }

  if (key === null) {
    return null;
  }

  return JSON.parse(key) as ServerSession;
}
