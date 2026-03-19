import { describe, expect, it, vi } from "vitest";

import { listHomeEvents } from "./events";

describe("listHomeEvents", () => {
  it("loads the newest events from the API and normalizes them for the homepage", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        items: [
          {
            id: "11111111-1111-1111-1111-111111111111",
            title: "Central bank surprise guidance",
            kind: "policy",
            status: "active",
            severity: "high",
            uncertainty_level: "medium",
            primary_region: "United States",
            primary_asset_class: "rates",
            latest_version_id: null,
            current_primary_branch_id: null,
            updated_at: "2026-03-19T02:00:00Z",
          },
        ],
        meta: {
          has_more: false,
          next_cursor: null,
        },
      }),
    });

    await expect(
      listHomeEvents({
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
        limit: 6,
      }),
    ).resolves.toEqual({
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

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/events?limit=6",
      expect.objectContaining({
        cache: "no-store",
      }),
    );
  });

  it("returns an empty state payload when the API is unavailable", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: false,
      status: 503,
    });

    await expect(
      listHomeEvents({
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      items: [],
      error: "Live event feed is temporarily unavailable.",
    });
  });
});
