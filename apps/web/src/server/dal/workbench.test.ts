import { describe, expect, it, vi } from "vitest";

import { getEventWorkbench } from "./workbench";

describe("getEventWorkbench", () => {
  it("normalizes workbench data for the event workbench page", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        event_id: "11111111-1111-1111-1111-111111111111",
        version_id: "22222222-2222-2222-2222-222222222222",
        branch_tree: {
          id: "33333333-3333-3333-3333-333333333333",
          name: "Base case",
          branch_kind: "base",
          branch_depth: 0,
          is_primary: true,
          is_active: true,
          probability: 0.82,
          confidence: 0.68,
          children: [],
        },
        group_matrix: [
          {
            group_code: "macro_fast_money",
            group_state: "aggressive",
            T1D: "buy dips",
            T3D: null,
            T2W: null,
            T1M: "fade later",
          },
        ],
        pricing_state: {
          state: "partially_priced",
          squeeze_risk_score: 0.71,
          liquidity_fragility_score: 0.66,
        },
        heatmap: [
          {
            asset_key: "US2Y",
            horizon: "T1D",
            heat_score: 0.82,
            price_direction: "down",
          },
        ],
        advice_summary: [
          {
            id: "44444444-4444-4444-4444-444444444444",
            type: "defense",
            title: "Stay defensive in front-end duration",
            confidence: 0.79,
            review_status: "draft",
          },
        ],
      }),
    });

    await expect(
      getEventWorkbench({
        eventId: "11111111-1111-1111-1111-111111111111",
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      workbench: {
        eventId: "11111111-1111-1111-1111-111111111111",
        versionId: "22222222-2222-2222-2222-222222222222",
        branchTree: {
          id: "33333333-3333-3333-3333-333333333333",
          name: "Base case",
          branchKind: "base",
          branchDepth: 0,
          isPrimary: true,
          isActive: true,
          probability: 0.82,
          confidence: 0.68,
          children: [],
        },
        groupMatrix: [
          {
            groupCode: "macro_fast_money",
            groupState: "aggressive",
            T1D: "buy dips",
            T3D: null,
            T2W: null,
            T1M: "fade later",
          },
        ],
        pricingState: {
          state: "partially_priced",
          squeezeRiskScore: 0.71,
          liquidityFragilityScore: 0.66,
        },
        heatmap: [
          {
            assetKey: "US2Y",
            horizon: "T1D",
            heatScore: 0.82,
            priceDirection: "down",
          },
        ],
        adviceSummary: [
          {
            id: "44444444-4444-4444-4444-444444444444",
            type: "defense",
            title: "Stay defensive in front-end duration",
            confidence: 0.79,
            reviewStatus: "draft",
          },
        ],
      },
      error: null,
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/events/11111111-1111-1111-1111-111111111111/workbench",
      expect.objectContaining({
        cache: "no-store",
      }),
    );
  });

  it("returns a page-friendly error payload when the workbench feed is unavailable", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: false,
      status: 503,
    });

    await expect(
      getEventWorkbench({
        eventId: "11111111-1111-1111-1111-111111111111",
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      workbench: null,
      error: "Event workbench is temporarily unavailable.",
    });
  });
});
