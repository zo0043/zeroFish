import { afterEach, describe, expect, it, vi } from "vitest";

import type { ServerSession } from "@/server/auth/__init__";

import { approveAdviceReview, getEventWorkbench, rejectAdviceReview } from "./workbench";

const session: ServerSession = {
  userId: "reviewer@example.com",
  workspaceId: "00000000-0000-0000-0000-000000000001",
  roles: ["risk_manager"],
  attributes: {},
  bearerToken: null,
};

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("getEventWorkbench", () => {
  it("normalizes workbench data for the event workbench page", async () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const fetchImpl = vi
      .fn()
      .mockResolvedValueOnce({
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
            children: [
              {
                id: "55555555-5555-5555-5555-555555555555",
                name: "Dollar squeeze what-if",
                branch_kind: "secondary_shock",
                branch_depth: 1,
                is_primary: false,
                is_active: true,
                probability: 0.35,
                confidence: 0.57,
                compare_context: {
                  branch_id: "55555555-5555-5555-5555-555555555555",
                  version_id: "22222222-2222-2222-2222-222222222222",
                },
                children: [],
              },
            ],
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
          narratives: [
            {
              id: "66666666-6666-6666-6666-666666666666",
              label: "Growth scare narrative",
              cluster_kind: "narrative",
              prominence_score: 0.88,
              velocity_score: 0.73,
              source_diversity_score: 0.54,
              risk_flag: "normal",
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
      })
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          items: [
            {
              id: "44444444-4444-4444-4444-444444444444",
              event_id: "11111111-1111-1111-1111-111111111111",
              event_version_id: "22222222-2222-2222-2222-222222222222",
              branch_id: null,
              output_mode: "research",
              advice_type: "defense",
              title: "Stay defensive in front-end duration",
              thesis: "Preserve optionality",
              time_window: "T1D",
              trigger_conditions: {},
              exit_conditions: {},
              invalidation_conditions: {},
              major_risks: [],
              confidence: 0.79,
              review_status: "draft",
              reviewed_by: null,
              reviewed_at: null,
              created_at: "2026-03-20T12:00:00Z",
            },
          ],
        }),
      });

    await expect(
      getEventWorkbench({
        eventId: "11111111-1111-1111-1111-111111111111",
        session,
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
            compareContext: null,
            children: [
              {
                id: "55555555-5555-5555-5555-555555555555",
                name: "Dollar squeeze what-if",
                branchKind: "secondary_shock",
                branchDepth: 1,
                isPrimary: false,
                isActive: true,
                probability: 0.35,
                confidence: 0.57,
                compareContext: {
                  branchId: "55555555-5555-5555-5555-555555555555",
                  versionId: "22222222-2222-2222-2222-222222222222",
                },
                children: [],
              },
            ],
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
        narratives: [
          {
            id: "66666666-6666-6666-6666-666666666666",
            label: "Growth scare narrative",
            clusterKind: "narrative",
            prominenceScore: 0.88,
            velocityScore: 0.73,
            sourceDiversityScore: 0.54,
            riskFlag: "normal",
          },
        ],
        adviceSummary: [
          {
            id: "44444444-4444-4444-4444-444444444444",
            type: "defense",
            title: "Stay defensive in front-end duration",
            confidence: 0.79,
            reviewStatus: "draft",
            outputMode: "research",
            reviewedBy: null,
            reviewedAt: null,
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
    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/events/11111111-1111-1111-1111-111111111111/advice?version_id=22222222-2222-2222-2222-222222222222",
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
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      workbench: null,
      error: "Event workbench is temporarily unavailable.",
    });
  });

  it("returns a safe empty payload without calling the API when the session is missing", async () => {
    const fetchImpl = vi.fn();

    await expect(
      getEventWorkbench({
        eventId: "11111111-1111-1111-1111-111111111111",
        fetchImpl,
        session: null,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      workbench: null,
      error: "Event workbench is temporarily unavailable.",
    });

    expect(fetchImpl).not.toHaveBeenCalled();
  });

  it("posts an approval decision for reviewer-capable users", async () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        id: "44444444-4444-4444-4444-444444444444",
        review_status: "approved",
        reviewed_by: "risk-chair",
        reviewed_at: "2026-03-20T12:30:00Z",
      }),
    });

    await expect(
      approveAdviceReview({
        adviceId: "44444444-4444-4444-4444-444444444444",
        outputMode: "research",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      advice: {
        id: "44444444-4444-4444-4444-444444444444",
        reviewStatus: "approved",
        reviewedBy: "risk-chair",
        reviewedAt: "2026-03-20T12:30:00Z",
      },
      error: null,
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/advice/44444444-4444-4444-4444-444444444444/approve",
      expect.objectContaining({
        method: "POST",
        headers: expect.objectContaining({
          "Idempotency-Key": expect.any(String),
        }),
        body: JSON.stringify({ output_mode: "research" }),
      }),
    );
  });

  it("requires a rejection reason before calling the reject endpoint", async () => {
    const fetchImpl = vi.fn();

    await expect(
      rejectAdviceReview({
        adviceId: "44444444-4444-4444-4444-444444444444",
        reason: "   ",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      advice: null,
      error: "A rejection reason is required.",
    });

    expect(fetchImpl).not.toHaveBeenCalled();
  });

  it("sends an idempotency key with the reject request", async () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        id: "44444444-4444-4444-4444-444444444444",
        review_status: "rejected",
        reviewed_by: "risk-chair",
        reviewed_at: "2026-03-20T12:45:00Z",
      }),
    });

    await rejectAdviceReview({
      adviceId: "44444444-4444-4444-4444-444444444444",
      reason: "Need stronger evidence",
      session,
      fetchImpl,
      baseUrl: "http://127.0.0.1:8000",
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/advice/44444444-4444-4444-4444-444444444444/reject",
      expect.objectContaining({
        method: "POST",
        headers: expect.objectContaining({
          "Idempotency-Key": expect.any(String),
        }),
      }),
    );
  });

  it("blocks review mutations when the session lacks advice review permission", async () => {
    const fetchImpl = vi.fn();
    const unauthorizedSession: ServerSession = {
      ...session,
      roles: ["auditor"],
    };

    await expect(
      approveAdviceReview({
        adviceId: "44444444-4444-4444-4444-444444444444",
        outputMode: "research",
        session: unauthorizedSession,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      advice: null,
      error: "Unable to review the advice right now.",
    });

    await expect(
      rejectAdviceReview({
        adviceId: "44444444-4444-4444-4444-444444444444",
        reason: "Need stronger evidence",
        session: unauthorizedSession,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      advice: null,
      error: "Unable to review the advice right now.",
    });

    expect(fetchImpl).not.toHaveBeenCalled();
  });
});
