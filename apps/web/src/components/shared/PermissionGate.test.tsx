import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { PermissionGate } from "./PermissionGate";

describe("PermissionGate", () => {
  it("renders children when allowed", () => {
    const markup = renderToStaticMarkup(
      <PermissionGate allowed>
        <span>Allowed content</span>
      </PermissionGate>,
    );

    expect(markup).toContain("Allowed content");
  });

  it("renders fallback content when denied", () => {
    const markup = renderToStaticMarkup(
      <PermissionGate allowed={false} fallback={<span>Denied content</span>}>
        <span>Allowed content</span>
      </PermissionGate>,
    );

    expect(markup).toContain("Denied content");
    expect(markup).not.toContain("Allowed content");
  });

  it("renders nothing when denied without fallback", () => {
    const markup = renderToStaticMarkup(
      <PermissionGate allowed={false}>
        <span>Allowed content</span>
      </PermissionGate>,
    );

    expect(markup).toBe("");
  });
});
