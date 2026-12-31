import { describe, expect, it } from "vitest";

import { metadata } from "./layout";

describe("RootLayout metadata", () => {
  it("configures a default title and shared title template", () => {
    expect(metadata.title).toEqual({
      default: "zeroFish",
      template: "%s | zeroFish",
    });
  });
});
