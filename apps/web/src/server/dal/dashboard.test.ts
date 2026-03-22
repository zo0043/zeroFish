import { describe, expect, it, vi } from "vitest";

import type { ServerSession } from "@/server/auth/__init__";

import { getEventDashboard } from "./dashboard";

const session: ServerSession = {
  userId: "reviewer@example.com",
  workspaceId: "00000000-0000-0000-0000-000000000001",
  roles: ["risk_manager"],
  attributes: {},
  bearerToken: null,
};

describe("getEventDashboard", () => {
  it("normalizes dashboard data for the event detail page", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        event: {
          id: "11111111-1111-1111-1111-111111111111",
          title: "Cross-border liquidity shock",
          kind: "geopolitical",
          status: "active",
          severity: "critical",
          uncertainty_level: "high",
          primary_region: "EMEA",
          primary_asset_class: "rates",
          latest_version_id: "22222222-2222-2222-2222-222222222222",
          current_primary_branch_id: "33333333-3333-3333-3333-333333333333",
          updated_at: "2026-03-19T08:30:00Z",
        },
        baseline: {
          macro_regime: "policy_tightening",
          expectation_gap: 0.72,
          crowding_score: 0.66,
          liquidity_score: 0.44,
          pricing_state_hint: "partially_priced",
        },
        primary_branch: {
          id: "33333333-3333-3333-3333-333333333333",
          name: "Base case",
          probability: 0.82,
          confidence: null,
        },
        top_evidence: [
          {
            id: "44444444-4444-4444-4444-444444444444",
            source_type: "official",
            title: "Central bank press conference",
            published_at: "2026-03-19T07:00:00Z",
            credibility_score: 0.94,
          },
        ],
        last_change_summary: "Projection refreshed from the latest baseline snapshot",
      }),
    });

    await expect(
      getEventDashboard({
        eventId: "11111111-1111-1111-1111-111111111111",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      dashboard: {
        event: {
          id: "11111111-1111-1111-1111-111111111111",
          title: "Cross-border liquidity shock",
          kind: "geopolitical",
          status: "active",
          severity: "critical",
          uncertaintyLevel: "high",
          primaryRegion: "EMEA",
          primaryAssetClass: "rates",
          updatedAt: "2026-03-19T08:30:00Z",
        },
        baseline: {
          macroRegime: "policy_tightening",
          expectationGap: 0.72,
          crowdingScore: 0.66,
          liquidityScore: 0.44,
          pricingStateHint: "partially_priced",
        },
        primaryBranch: {
          id: "33333333-3333-3333-3333-333333333333",
          name: "Base case",
          probability: 0.82,
        },
        topEvidence: [
          {
            id: "44444444-4444-4444-4444-444444444444",
            sourceType: "official",
            title: "Central bank press conference",
            publishedAt: "2026-03-19T07:00:00Z",
            credibilityScore: 0.94,
          },
        ],
        lastChangeSummary: "Projection refreshed from the latest baseline snapshot",
      },
      bootstrap: null,
      error: null,
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/events/11111111-1111-1111-1111-111111111111/dashboard",
      expect.objectContaining({
        cache: "no-store",
      }),
    );
  });

  it("returns a page-friendly error payload when the dashboard feed is unavailable", async () => {
    const fetchImpl = vi
      .fn()
      .mockResolvedValueOnce({
        ok: false,
        status: 503,
      })
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          id: "11111111-1111-1111-1111-111111111111",
          workspace_id: "99999999-9999-9999-9999-999999999999",
          title: "Cross-border liquidity shock",
          slug: "cross-border-liquidity-shock",
          kind: "geopolitical",
          status: "active",
          severity: "critical",
          uncertainty_level: "high",
          started_at: "2026-03-19T08:00:00Z",
          primary_region: "EMEA",
          primary_asset_class: "rates",
          latest_version_id: null,
          current_baseline_snapshot_id: null,
          current_primary_branch_id: null,
          created_at: "2026-03-19T07:30:00Z",
          updated_at: "2026-03-19T08:30:00Z",
        }),
      });

    await expect(
      getEventDashboard({
        eventId: "11111111-1111-1111-1111-111111111111",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      dashboard: null,
      bootstrap: {
        id: "11111111-1111-1111-1111-111111111111",
        title: "Cross-border liquidity shock",
        kind: "geopolitical",
        status: "active",
        severity: "critical",
        uncertaintyLevel: "high",
        startedAt: "2026-03-19T08:00:00Z",
        primaryRegion: "EMEA",
        primaryAssetClass: "rates",
        updatedAt: "2026-03-19T08:30:00Z",
      },
      error: null,
    });
  });

  it("returns a safe empty payload without calling the API when the session is missing", async () => {
    const fetchImpl = vi.fn();

    await expect(
      getEventDashboard({
        eventId: "11111111-1111-1111-1111-111111111111",
        fetchImpl,
        session: null,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      dashboard: null,
      bootstrap: null,
      error: "Event dashboard is temporarily unavailable.",
    });

    expect(fetchImpl).not.toHaveBeenCalled();
  });
});
