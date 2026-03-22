import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import UnauthorizedView from "./unauthorized";

describe("UnauthorizedView", () => {
  it("renders a stable unauthorized fallback boundary", () => {
    const markup = renderToStaticMarkup(<UnauthorizedView />);

    expect(markup).toContain("Unauthorized");
    expect(markup).toContain("Access denied");
    expect(markup).toContain("does not have access");
  });
});
