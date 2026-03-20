import { beforeEach, describe, expect, it, vi } from "vitest";

const { cookiesMock } = vi.hoisted(() => ({
  cookiesMock: vi.fn(),
}));

vi.mock("next/headers", () => ({
  cookies: cookiesMock,
}));

import { getServerSession, getSessionCookieName, parseSessionTokenPayload, requireServerSession } from "./session";

function encodePayload(payload: object) {
  return Buffer.from(JSON.stringify(payload), "utf8").toString("base64url");
}

describe("session auth", () => {
  beforeEach(() => {
    cookiesMock.mockReset();
    delete process.env.AUTH_SESSION_COOKIE_NAME;
    delete process.env.API_AUTH_SESSION_COOKIE_NAME;
  });

  it("parses JWT-style payloads into claim objects", () => {
    const token = `header.${encodePayload({ sub: "user-1", workspace_id: "ws-1", roles: ["admin"] })}.sig`;

    expect(parseSessionTokenPayload(token)).toEqual({
      sub: "user-1",
      workspace_id: "ws-1",
      roles: ["admin"],
    });
  });

  it("returns null for malformed session tokens", () => {
    expect(parseSessionTokenPayload("not-json")).toBeNull();
  });

  it("reads the configured session cookie name", () => {
    process.env.API_AUTH_SESSION_COOKIE_NAME = "api-session";
    expect(getSessionCookieName()).toBe("api-session");
    process.env.AUTH_SESSION_COOKIE_NAME = "web-session";
    expect(getSessionCookieName()).toBe("web-session");
  });

  it("maps cookie token claims into a server session", async () => {
    const token = `header.${encodePayload({
      preferred_username: "operator-1",
      workspace_id: "00000000-0000-0000-0000-000000000333",
      realm_access: { roles: ["auditor", "risk_manager"] },
      attributes: { desk: "macro" },
    })}.sig`;
    cookiesMock.mockResolvedValue({
      get: (name: string) => (name === "session" ? { value: token } : undefined),
    });

    await expect(getServerSession()).resolves.toEqual({
      userId: "operator-1",
      workspaceId: "00000000-0000-0000-0000-000000000333",
      roles: ["auditor", "risk_manager"],
      attributes: { desk: "macro" },
      token,
    });
  });

  it("throws when a required server session is missing", async () => {
    cookiesMock.mockResolvedValue({
      get: () => undefined,
    });

    await expect(requireServerSession()).rejects.toThrow("Missing or invalid server session.");
  });
});
