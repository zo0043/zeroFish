import { createHmac } from "node:crypto";

export type ServerSession = {
  userId: string;
  workspaceId: string;
  roles: string[];
  attributes: Record<string, string>;
  bearerToken: string | null;
};

type SessionPayload = {
  sub?: unknown;
  user_id?: unknown;
  workspace_id?: unknown;
  roles?: unknown;
  attributes?: unknown;
};

const SESSION_COOKIE_NAME = "zf_session";
const SESSION_SIGNATURE_COOKIE_NAME = "zf_session_sig";

function getSessionSecret() {
  return process.env.AUTH_SESSION_SECRET ?? null;
}

function createSessionSignature(payload: string) {
  const secret = getSessionSecret();
  if (!secret) {
    throw new Error("AUTH_SESSION_SECRET must be configured for cookie-backed sessions");
  }
  return createHmac("sha256", secret).update(payload).digest("hex");
}

function hasValidSessionSignature(payload: string, signature: string | null | undefined) {
  if (!signature || !getSessionSecret()) {
    return false;
  }
  return createSessionSignature(payload) === signature;
}

export function parseServerSession(payload: string | null | undefined, signature?: string | null): ServerSession | null {
  if (!payload || !hasValidSessionSignature(payload, signature)) {
    return null;
  }

  let parsed: SessionPayload;
  try {
    parsed = JSON.parse(payload) as SessionPayload;
  } catch {
    return null;
  }

  const userId = resolveUserId(parsed);
  const workspaceId = resolveWorkspaceId(parsed);
  const roles = resolveRoles(parsed);
  if (!userId || !workspaceId || roles.length === 0) {
    return null;
  }

  return {
    userId,
    workspaceId,
    roles,
    attributes: resolveAttributes(parsed),
    bearerToken: null,
  };
}

export async function resolveServerSession(): Promise<ServerSession | null> {
  const { cookies, headers } = await import("next/headers");

  const headerStore = await headers();
  const authorization = headerStore.get("authorization");
  if (authorization?.toLowerCase().startsWith("bearer ")) {
    const token = authorization.slice("bearer ".length).trim();
    const sessionFromToken = parseBearerTokenSession(token);
    if (sessionFromToken) {
      return {
        ...sessionFromToken,
        bearerToken: token,
      };
    }
  }

  const cookieStore = await cookies();
  const sessionPayload = cookieStore.get(SESSION_COOKIE_NAME)?.value;
  const sessionSignature = cookieStore.get(SESSION_SIGNATURE_COOKIE_NAME)?.value;
  return parseServerSession(sessionPayload, sessionSignature);
}

export async function resolveServerSessionInput(session?: ServerSession | null): Promise<ServerSession | null> {
  return session === undefined ? resolveServerSession() : session;
}

export function withSessionHeaders(session: ServerSession, headers: Record<string, string>): Record<string, string> {
  if (!session.bearerToken) {
    const payload = JSON.stringify({
      user_id: session.userId,
      workspace_id: session.workspaceId,
      roles: session.roles,
      attributes: session.attributes,
    });
    const signature = createSessionSignature(payload);

    return {
      ...headers,
      "X-ZeroFish-Session": payload,
      "X-ZeroFish-Session-Signature": signature,
    };
  }

  return {
    ...headers,
    Authorization: `Bearer ${session.bearerToken}`,
  };
}

function resolveUserId(payload: SessionPayload): string | null {
  const value = payload.user_id ?? payload.sub;
  return typeof value === "string" && value.length > 0 ? value : null;
}

function resolveWorkspaceId(payload: SessionPayload): string | null {
  return typeof payload.workspace_id === "string" && payload.workspace_id.length > 0
    ? payload.workspace_id
    : null;
}

function resolveRoles(payload: SessionPayload): string[] {
  if (!Array.isArray(payload.roles)) {
    return [];
  }
  return payload.roles.filter((role): role is string => typeof role === "string" && role.length > 0);
}

function resolveAttributes(payload: SessionPayload): Record<string, string> {
  if (!payload.attributes || typeof payload.attributes !== "object") {
    return {};
  }
  return Object.entries(payload.attributes).reduce<Record<string, string>>((acc, [key, value]) => {
    acc[key] = String(value);
    return acc;
  }, {});
}

function parseBearerTokenSession(token: string): Omit<ServerSession, "bearerToken"> | null {
  const payloadSegment = token.split(".")[1];
  if (!payloadSegment) {
    return null;
  }

  let payload: SessionPayload;
  try {
    const padded = payloadSegment + "=".repeat((4 - (payloadSegment.length % 4)) % 4);
    const decoded = Buffer.from(padded.replace(/-/g, "+").replace(/_/g, "/"), "base64").toString(
      "utf-8",
    );
    payload = JSON.parse(decoded) as SessionPayload;
  } catch {
    return null;
  }

  const userId = resolveUserId(payload);
  const workspaceId = resolveWorkspaceId(payload);
  const roles = resolveRoles(payload);
  if (!userId || !workspaceId || roles.length === 0) {
    return null;
  }

  return {
    userId,
    workspaceId,
    roles,
    attributes: resolveAttributes(payload),
  };
}

export { parseBearerTokenSession };
