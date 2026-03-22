import { afterEach, describe, expect, it, vi } from "vitest";

import { middleware } from "./middleware";
import { withSessionHeaders } from "@/server/auth/session";

function buildRequest({
  pathname,
  sessionCookie,
  sessionSignature,
  authorization,
}: {
  pathname: string;
  sessionCookie?: string;
  sessionSignature?: string;
  authorization?: string;
}) {
  return {
    nextUrl: new URL(`http://testserver${pathname}`),
    url: `http://testserver${pathname}`,
    cookies: {
      get: (key: string) => {
        if (key === "zf_session" && sessionCookie) {
          return { name: "zf_session", value: sessionCookie };
        }
        if (key === "zf_session_sig" && sessionSignature) {
          return { name: "zf_session_sig", value: sessionSignature };
        }
        return undefined;
      },
    },
    headers: {
      get: (key: string) => {
        if (key.toLowerCase() === "authorization") {
          return authorization ?? null;
        }
        return null;
      },
    },
  };
}

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("middleware", () => {
  it("redirects protected routes to /unauthorized when no auth is present", () => {
    const response = middleware(buildRequest({ pathname: "/events/new" }) as never);

    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toBe("http://testserver/unauthorized");
  });

  it("allows protected routes when a valid session cookie is present", () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const sessionPayload = JSON.stringify({
      user_id: "reviewer@example.com",
      workspace_id: "00000000-0000-0000-0000-000000000001",
      roles: ["admin"],
      attributes: {},
    });
    const signedHeaders = withSessionHeaders(
      {
        userId: "reviewer@example.com",
        workspaceId: "00000000-0000-0000-0000-000000000001",
        roles: ["admin"],
        attributes: {},
        bearerToken: null,
      },
      {},
    );
    const response = middleware(
      buildRequest({
        pathname: "/events/new",
        sessionCookie: sessionPayload,
        sessionSignature: signedHeaders["X-ZeroFish-Session-Signature"],
      }) as never,
    );

    expect(response.status).toBe(200);
  });

  it("redirects when the session secret is not configured", () => {
    const sessionPayload = JSON.stringify({
      user_id: "reviewer@example.com",
      workspace_id: "00000000-0000-0000-0000-000000000001",
      roles: ["admin"],
      attributes: {},
    });

    const response = middleware(
      buildRequest({
        pathname: "/events/new",
        sessionCookie: sessionPayload,
        sessionSignature: "any-signature",
      }) as never,
    );

    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toBe("http://testserver/unauthorized");
  });

  it("redirects when the session cookie is unsigned", () => {
    const response = middleware(
      buildRequest({
        pathname: "/events/new",
        sessionCookie: JSON.stringify({
          user_id: "reviewer@example.com",
          workspace_id: "00000000-0000-0000-0000-000000000001",
          roles: ["admin"],
        }),
      }) as never,
    );

    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toBe("http://testserver/unauthorized");
  });

  it("redirects when a bearer token is present but cannot be parsed into a session", () => {
    const response = middleware(
      buildRequest({
        pathname: "/events/new",
        authorization: "Bearer not-a-jwt",
      }) as never,
    );

    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toBe("http://testserver/unauthorized");
  });
});
