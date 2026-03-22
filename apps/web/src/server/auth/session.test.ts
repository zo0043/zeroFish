import { afterEach, describe, expect, it, vi } from "vitest";

import { parseServerSession, withSessionHeaders } from "./session";

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("parseServerSession", () => {
  it("parses a valid server session payload for DAL consumption", () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const payload = JSON.stringify({
      user_id: "reviewer@example.com",
      workspace_id: "00000000-0000-0000-0000-000000000001",
      roles: ["admin", "risk_manager"],
      attributes: { desk: "macro" },
    });
    const headers = withSessionHeaders(
      {
        userId: "reviewer@example.com",
        workspaceId: "00000000-0000-0000-0000-000000000001",
        roles: ["admin", "risk_manager"],
        attributes: { desk: "macro" },
        bearerToken: null,
      },
      {},
    );
    const session = parseServerSession(payload, headers["X-ZeroFish-Session-Signature"]);

    expect(session).toEqual({
      userId: "reviewer@example.com",
      workspaceId: "00000000-0000-0000-0000-000000000001",
      roles: ["admin", "risk_manager"],
      attributes: { desk: "macro" },
      bearerToken: null,
    });
  });

  it("returns null for malformed session payloads", () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    expect(parseServerSession("not-json")).toBeNull();
    expect(parseServerSession(JSON.stringify({ user_id: "", roles: [] }))).toBeNull();
  });

  it("returns null when the session signature is missing or invalid", () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const payload = JSON.stringify({
      user_id: "reviewer@example.com",
      workspace_id: "00000000-0000-0000-0000-000000000001",
      roles: ["risk_manager"],
      attributes: {},
    });

    expect(parseServerSession(payload)).toBeNull();
    expect(parseServerSession(payload, "invalid-signature")).toBeNull();
  });

  it("signs server session payloads when no bearer token is present", () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const headers = withSessionHeaders(
      {
        userId: "reviewer@example.com",
        workspaceId: "00000000-0000-0000-0000-000000000001",
        roles: ["risk_manager"],
        attributes: {},
        bearerToken: null,
      },
      { Accept: "application/json" },
    );

    expect(headers).toEqual(
      expect.objectContaining({
        Accept: "application/json",
        "X-ZeroFish-Session": expect.any(String),
        "X-ZeroFish-Session-Signature": expect.any(String),
      }),
    );
  });

  it("returns null when the session secret is not configured", () => {
    const payload = JSON.stringify({
      user_id: "reviewer@example.com",
      workspace_id: "00000000-0000-0000-0000-000000000001",
      roles: ["risk_manager"],
      attributes: {},
    });

    expect(parseServerSession(payload, "any-signature")).toBeNull();
  });

  it("throws when signing session headers without an explicit session secret", () => {
    expect(() =>
      withSessionHeaders(
        {
          userId: "reviewer@example.com",
          workspaceId: "00000000-0000-0000-0000-000000000001",
          roles: ["risk_manager"],
          attributes: {},
          bearerToken: null,
        },
        { Accept: "application/json" },
      ),
    ).toThrowError("AUTH_SESSION_SECRET must be configured for cookie-backed sessions");
  });
});
