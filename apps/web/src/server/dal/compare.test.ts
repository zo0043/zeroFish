import { afterEach, describe, expect, it, vi } from "vitest";

import type { ServerSession } from "@/server/auth/__init__";

import { getEventExperimentCompare } from "./compare";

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

describe("getEventExperimentCompare", () => {
  it("normalizes compare data for baseline and experiment branches", async () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        event_id: "11111111-1111-1111-1111-111111111111",
        version_id: "22222222-2222-2222-2222-222222222222",
        baseline_branch: {
          id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
          event_id: "11111111-1111-1111-1111-111111111111",
          parent_branch_id: null,
          branch_kind: "base",
          name: "Base case",
          description: "Primary scenario",
          branch_depth: 0,
          is_primary: true,
          is_active: true,
          trigger_conditions: {},
          invalidation_conditions: {},
          time_window: {},
          probability: 1,
          confidence: 0.5,
          created_at: "2026-03-22T00:00:00Z",
          updated_at: "2026-03-22T00:00:00Z",
        },
        experiment_branch: {
          id: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
          event_id: "11111111-1111-1111-1111-111111111111",
          parent_branch_id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
          branch_kind: "secondary_shock",
          name: "Dollar squeeze what-if",
          description: "Experiment branch",
          branch_depth: 1,
          is_primary: false,
          is_active: true,
          trigger_conditions: {},
          invalidation_conditions: {},
          time_window: {},
          probability: 0.35,
          confidence: 0.57,
          created_at: "2026-03-22T00:00:00Z",
          updated_at: "2026-03-22T00:00:00Z",
        },
        baseline: {
          group_matrix: [{ group_code: "macro_fast_money", group_state: "aggressive", T1D: "buy dips", T3D: null, T2W: null, T1M: "fade later" }],
          pricing_state: { id: "p1", event_id: "11111111-1111-1111-1111-111111111111", event_version_id: "22222222-2222-2222-2222-222222222222", branch_id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", state: "partially_priced", squeeze_risk_score: 0.71, volatility_shock_score: 0.77, liquidity_fragility_score: 0.66, stop_out_risk_score: 0.44, rationale: "baseline", created_at: "2026-03-22T00:00:00Z" },
          market_impacts: [{ id: "m1", event_id: "11111111-1111-1111-1111-111111111111", event_version_id: "22222222-2222-2222-2222-222222222222", branch_id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", asset_class: "rates", asset_key: "US2Y", horizon: "T1D", price_direction: "down", volatility_direction: "up", liquidity_direction: "down", correlation_shift: null, heat_score: 0.82, created_at: "2026-03-22T00:00:00Z" }],
          advice: [],
        },
        experiment: {
          group_matrix: [{ group_code: "macro_fast_money", group_state: "squeezed", T1D: "forced covering", T3D: null, T2W: null, T1M: null }],
          pricing_state: { id: "p2", event_id: "11111111-1111-1111-1111-111111111111", event_version_id: "22222222-2222-2222-2222-222222222222", branch_id: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", state: "unpriced", squeeze_risk_score: 0.92, volatility_shock_score: 0.83, liquidity_fragility_score: 0.74, stop_out_risk_score: 0.61, rationale: "experiment", created_at: "2026-03-22T00:00:00Z" },
          market_impacts: [{ id: "m2", event_id: "11111111-1111-1111-1111-111111111111", event_version_id: "22222222-2222-2222-2222-222222222222", branch_id: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", asset_class: "rates", asset_key: "US2Y", horizon: "T1D", price_direction: "down", volatility_direction: "up", liquidity_direction: "down", correlation_shift: null, heat_score: 0.94, created_at: "2026-03-22T00:00:00Z" }],
          advice: [{ id: "advice-1", title: "Review experiment branch: Dollar squeeze what-if", output_mode: "research", review_status: "draft", reviewed_by: null, reviewed_at: null }],
        },
        status: { compare_ready: true, missing_sections: [], message: null },
      }),
    });

    await expect(
      getEventExperimentCompare({
        eventId: "11111111-1111-1111-1111-111111111111",
        branchId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
        versionId: "22222222-2222-2222-2222-222222222222",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      compare: expect.objectContaining({
        eventId: "11111111-1111-1111-1111-111111111111",
        versionId: "22222222-2222-2222-2222-222222222222",
        baselineBranch: expect.objectContaining({ name: "Base case" }),
        experimentBranch: expect.objectContaining({ name: "Dollar squeeze what-if" }),
        status: { compareReady: true, missingSections: [], message: null },
        experiment: expect.objectContaining({
          advice: [
            {
              id: "advice-1",
              title: "Review experiment branch: Dollar squeeze what-if",
              outputMode: "research",
              reviewStatus: "draft",
              reviewedBy: null,
              reviewedAt: null,
            },
          ],
        }),
        summary: [
          "macro_fast_money T1D changed from buy dips to forced covering.",
          "Pricing state changed from partially_priced to unpriced.",
          "Largest market heat change: US2Y moved by 0.12.",
        ],
      }),
      error: null,
    });
  });

  it("returns a no-delta summary when baseline and experiment are materially unchanged", async () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        event_id: "11111111-1111-1111-1111-111111111111",
        version_id: "22222222-2222-2222-2222-222222222222",
        baseline_branch: { id: "a", event_id: "11111111-1111-1111-1111-111111111111", parent_branch_id: null, branch_kind: "base", name: "Base case", description: "Primary", branch_depth: 0, is_primary: true, is_active: true, trigger_conditions: {}, invalidation_conditions: {}, time_window: {}, probability: 1, confidence: 0.5, created_at: "2026-03-22T00:00:00Z", updated_at: "2026-03-22T00:00:00Z" },
        experiment_branch: { id: "b", event_id: "11111111-1111-1111-1111-111111111111", parent_branch_id: "a", branch_kind: "secondary_shock", name: "Experiment", description: "Experiment", branch_depth: 1, is_primary: false, is_active: true, trigger_conditions: {}, invalidation_conditions: {}, time_window: {}, probability: 0.35, confidence: 0.57, created_at: "2026-03-22T00:00:00Z", updated_at: "2026-03-22T00:00:00Z" },
        baseline: {
          group_matrix: [{ group_code: "macro_fast_money", group_state: "aggressive", T1D: "buy dips", T3D: null, T2W: null, T1M: null }],
          pricing_state: { state: "partially_priced", squeeze_risk_score: 0.71, liquidity_fragility_score: 0.66 },
          market_impacts: [{ asset_key: "US2Y", horizon: "T1D", heat_score: 0.82, price_direction: "down" }],
          advice: [],
        },
        experiment: {
          group_matrix: [{ group_code: "macro_fast_money", group_state: "aggressive", T1D: "buy dips", T3D: null, T2W: null, T1M: null }],
          pricing_state: { state: "partially_priced", squeeze_risk_score: 0.71, liquidity_fragility_score: 0.66 },
          market_impacts: [{ asset_key: "US2Y", horizon: "T1D", heat_score: 0.82, price_direction: "down" }],
          advice: [],
        },
        status: { compare_ready: true, missing_sections: [], message: null },
      }),
    });

    await expect(
      getEventExperimentCompare({
        eventId: "11111111-1111-1111-1111-111111111111",
        branchId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
        versionId: "22222222-2222-2222-2222-222222222222",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      compare: expect.objectContaining({
        summary: ["No material delta detected yet."],
      }),
      error: null,
    });
  });

  it("returns a page-friendly empty-state payload when compare is unavailable", async () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const fetchImpl = vi.fn().mockResolvedValue({ ok: false, status: 404 });

    await expect(
      getEventExperimentCompare({
        eventId: "11111111-1111-1111-1111-111111111111",
        branchId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
        versionId: "22222222-2222-2222-2222-222222222222",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      compare: null,
      error: "Experiment comparison is temporarily unavailable.",
    });
  });
});
