import { describe, expect, it } from "vitest";

import {
  ACCESS_DENIED_TITLE,
  DEFAULT_MAX_TITLE_SEGMENT_LENGTH,
  formatKindLabel,
  formatPageTitle,
  normalizeTitleSegment,
} from "./page-title";

describe("page-title helpers", () => {
  it("exports the canonical access denied title", () => {
    expect(ACCESS_DENIED_TITLE).toBe("Access denied");
  });

  it("trims and collapses whitespace in title segments", () => {
    expect(normalizeTitleSegment("  Central   bank\t\nguidance  ")).toBe("Central bank guidance");
    expect(normalizeTitleSegment("   ")).toBeNull();
    expect(normalizeTitleSegment(null)).toBeNull();
    expect(normalizeTitleSegment(undefined)).toBeNull();
  });

  it("truncates overly long entity names cleanly with an ellipsis", () => {
    const longTitle = "Central bank emergency liquidity intervention across global sovereign bond markets";
    const truncated = normalizeTitleSegment(longTitle, 40);

    expect(truncated).not.toBeNull();
    expect(truncated!.length).toBeLessThanOrEqual(40);
    expect(truncated!.endsWith("…")).toBe(true);
    expect(truncated).toBe("Central bank emergency liquidity interv…");
  });

  it("caps long titles using the default maximum segment length", () => {
    const overLimit = "A".repeat(DEFAULT_MAX_TITLE_SEGMENT_LENGTH + 25);
    const truncated = normalizeTitleSegment(overLimit);

    expect(truncated).toHaveLength(DEFAULT_MAX_TITLE_SEGMENT_LENGTH);
    expect(truncated?.endsWith("…")).toBe(true);
  });

  it("formats underscore-delimited kinds into sentence-cased labels", () => {
    expect(formatKindLabel("event_create")).toBe("Event create");
    expect(formatKindLabel("experiment_run")).toBe("Experiment run");
    expect(formatKindLabel("  projection_refresh  ")).toBe("Projection refresh");
    expect(formatKindLabel("   ")).toBeNull();
    expect(formatKindLabel(null)).toBeNull();
  });

  it("composes entity and context titles with entity first", () => {
    expect(
      formatPageTitle({
        entity: "Central bank guidance",
        fallback: "Event dashboard",
      }),
    ).toBe("Central bank guidance");

    expect(
      formatPageTitle({
        entity: "Dollar squeeze what-if",
        context: "Experiment comparison",
        fallback: "Experiment comparison",
      }),
    ).toBe("Dollar squeeze what-if | Experiment comparison");
  });

  it("falls back cleanly when entity is missing or blank", () => {
    expect(
      formatPageTitle({
        entity: "   ",
        context: "Event workbench",
        fallback: "Event workbench",
      }),
    ).toBe("Event workbench");

    expect(
      formatPageTitle({
        entity: null,
        fallback: "Event dashboard",
      }),
    ).toBe("Event dashboard");
  });

  it("avoids repeating identical entity and context labels", () => {
    expect(
      formatPageTitle({
        entity: "Event workbench",
        context: "Event workbench",
        fallback: "Event workbench",
      }),
    ).toBe("Event workbench");
  });
});
