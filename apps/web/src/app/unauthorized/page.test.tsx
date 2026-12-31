import { describe, expect, it } from "vitest";

import { metadata } from "./page";

describe("UnauthorizedPage metadata", () => {
  it("exports the Access denied title", () => {
    expect(metadata.title).toBe("Access denied");
  });
});
