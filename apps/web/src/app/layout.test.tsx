import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

const { getServerSessionMock, providersSpy } = vi.hoisted(() => ({
  getServerSessionMock: vi.fn(),
  providersSpy: vi.fn(),
}));

vi.mock("@/server/auth/session", () => ({
  getServerSession: getServerSessionMock,
}));

vi.mock("./providers", () => ({
  Providers: ({ children, initialSession }: { children: React.ReactNode; initialSession?: unknown }) => {
    providersSpy({ children, initialSession });
    return <div data-provider="shell">{children}</div>;
  },
}));

import RootLayout from "./layout";

describe("RootLayout", () => {
  beforeEach(() => {
    getServerSessionMock.mockReset();
    providersSpy.mockReset();
  });

  it("loads the server session once and passes a client-safe session into Providers", async () => {
    getServerSessionMock.mockResolvedValue({
      userId: "operator-1",
      workspaceId: "workspace-1",
      roles: ["risk_manager"],
      attributes: { desk: "macro" },
      token: "secret-token",
    });

    const markup = renderToStaticMarkup(
      await RootLayout({
        children: <main>shell child</main>,
      }),
    );

    expect(getServerSessionMock).toHaveBeenCalledTimes(1);
    expect(providersSpy.mock.calls[0]?.[0]?.initialSession).toEqual({
      userId: "operator-1",
      workspaceId: "workspace-1",
      roles: ["risk_manager"],
      attributes: { desk: "macro" },
    });
    expect(markup).toContain("shell child");
  });

  it("passes a null initial session through the shell when no server session exists", async () => {
    getServerSessionMock.mockResolvedValue(null);

    renderToStaticMarkup(
      await RootLayout({
        children: <main>shell child</main>,
      }),
    );

    expect(providersSpy.mock.calls[0]?.[0]?.initialSession).toBeNull();
  });
});
