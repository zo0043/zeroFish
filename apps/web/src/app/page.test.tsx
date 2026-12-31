import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

import HomePage, { metadata } from "./page";
import { listHomeEvents } from "@/server/dal/events";

vi.mock("@/server/dal/events", () => ({
  listHomeEvents: vi.fn(),
}));

const listHomeEventsMock = vi.mocked(listHomeEvents);

describe("HomePage", () => {
  beforeEach(() => {
    listHomeEventsMock.mockReset();
  });

  it("exports static page metadata", () => {
    expect(metadata.title).toBe("Live event workbench | zeroFish");
  });

  it("renders live event cards when the API returns events", async () => {
    listHomeEventsMock.mockResolvedValue({
      items: [
        {
          id: "11111111-1111-1111-1111-111111111111",
          title: "Central bank surprise guidance",
          kind: "policy",
          status: "active",
          severity: "high",
          uncertaintyLevel: "medium",
          primaryRegion: "United States",
          primaryAssetClass: "rates",
          updatedAt: "2026-03-19T02:00:00Z",
        },
      ],
      error: null,
    });

    const markup = renderToStaticMarkup(await HomePage());

    expect(markup).toContain("Live event workbench");
    expect(markup).toContain("Central bank surprise guidance");
    expect(markup).toContain("United States");
    expect(markup).toContain("rates");
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111"');
    expect(markup).toContain('href="/events/new"');
  });

  it("renders an actionable empty state when the live feed is unavailable", async () => {
    listHomeEventsMock.mockResolvedValue({
      items: [],
      error: "Live event feed is temporarily unavailable.",
    });

    const markup = renderToStaticMarkup(await HomePage());

    expect(markup).toContain("Live event feed is temporarily unavailable.");
    expect(markup).toContain("No live events in the MVP feed yet");
    expect(markup).toContain("Start the API service or create an event");
  });
});
