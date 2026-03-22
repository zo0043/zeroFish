import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { Providers } from "@/app/providers";

import { PermissionGate } from "./PermissionGate";

describe("PermissionGate", () => {
  it("renders children when the current session is allowed", () => {
    const markup = renderToStaticMarkup(
      <Providers
        session={{
          userId: "reviewer@example.com",
          workspaceId: "00000000-0000-0000-0000-000000000001",
          roles: ["risk_manager"],
          attributes: {},
          bearerToken: null,
        }}
      >
        <PermissionGate permission="reviewAdvice">
          <button type="button">Approve advice</button>
        </PermissionGate>
      </Providers>,
    );

    expect(markup).toContain("Approve advice");
  });

  it("renders the fallback when the current session is not allowed", () => {
    const markup = renderToStaticMarkup(
      <Providers
        session={{
          userId: "reviewer@example.com",
          workspaceId: "00000000-0000-0000-0000-000000000001",
          roles: ["researcher"],
          attributes: {},
          bearerToken: null,
        }}
      >
        <PermissionGate permission="reviewAdvice" fallback={<span>Hidden</span>}>
          <button type="button">Approve advice</button>
        </PermissionGate>
      </Providers>,
    );

    expect(markup).toContain("Hidden");
    expect(markup).not.toContain("Approve advice");
  });
});
