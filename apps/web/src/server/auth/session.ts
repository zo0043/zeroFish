import { cookies } from "next/headers";

type SessionClaims = {
  sub?: string;
  preferred_username?: string;
  workspace_id?: string;
  workspace?: string;
  roles?: unknown;
  realm_access?: {
    roles?: unknown;
  };
  attributes?: Record<string, string>;
};

export type ServerSession = {
  userId: string;
  workspaceId: string;
  roles: string[];
  attributes: Record<string, string>;
  token: string;
};

function normalizeRoles(value: unknown): string[] {
  if (Array.isArray(value)) {
    return value.filter((role): role is string => typeof role === "string" && role.length > 0);
  }
  if (typeof value === "string") {
    return value
      .split(",")
      .map((role) => role.trim())
      .filter((role) => role.length > 0);
  }
  return [];
}

function decodeBase64Url(value: string) {
  const normalized = value.replaceAll("-", "+").replaceAll("_", "/");
  const padded = normalized.padEnd(Math.ceil(normalized.length / 4) * 4, "=");
  return Buffer.from(padded, "base64").toString("utf8");
}

export function parseSessionTokenPayload(token: string): SessionClaims | null {
  const parts = token.split(".");
  const payloadPart = parts.length >= 2 ? parts[1] : token;

  try {
    const decoded = decodeBase64Url(payloadPart);
    const parsed = JSON.parse(decoded) as SessionClaims;
    return parsed;
  } catch {
    return null;
  }
}

function mapClaimsToSession(token: string, claims: SessionClaims): ServerSession | null {
  const userId = claims.preferred_username ?? claims.sub;
  const workspaceId = claims.workspace_id ?? claims.workspace;
  const roles = normalizeRoles(claims.roles ?? claims.realm_access?.roles);

  if (!userId || !workspaceId) {
    return null;
  }

  return {
    userId,
    workspaceId,
    roles,
    attributes: claims.attributes ?? {},
    token,
  };
}

export function getSessionCookieName() {
  return process.env.AUTH_SESSION_COOKIE_NAME ?? process.env.API_AUTH_SESSION_COOKIE_NAME ?? "session";
}

export async function getServerSession(): Promise<ServerSession | null> {
  const cookieStore = await cookies();
  const token = cookieStore.get(getSessionCookieName())?.value;

  if (!token) {
    return null;
  }

  const claims = parseSessionTokenPayload(token);
  if (!claims) {
    return null;
  }

  return mapClaimsToSession(token, claims);
}

export async function requireServerSession(): Promise<ServerSession> {
  const session = await getServerSession();
  if (!session) {
    throw new Error("Missing or invalid server session.");
  }
  return session;
}
