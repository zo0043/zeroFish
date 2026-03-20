import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ refresh: vi.fn() }),
}));

import { Providers, useSession } from "./providers";

function SessionProbe() {
  const session = useSession();
  const summary = session
    ? `${session.userId}|${session.workspaceId}|${session.roles.join(",")}|${session.attributes.desk ?? "none"}`
    : "guest";

  return <div>{summary}</div>;
}

describe("Providers", () => {
  it("exposes the initial shell session through context", () => {
    const markup = renderToStaticMarkup(
      <Providers
        initialSession={{
          userId: "operator-1",
          workspaceId: "workspace-1",
          roles: ["admin", "auditor"],
          attributes: { desk: "macro" },
        }}
      >
        <SessionProbe />
      </Providers>,
    );

    expect(markup).toContain("operator-1|workspace-1|admin,auditor|macro");
  });

  it("defaults the shell session context to null", () => {
    const markup = renderToStaticMarkup(
      <Providers>
        <SessionProbe />
      </Providers>,
    );

    expect(markup).toContain("guest");
  });
});
