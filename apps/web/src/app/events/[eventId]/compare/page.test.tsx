import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

import EventExperimentComparePage, { generateMetadata } from "./page";
import { resolveServerSession } from "@/server/auth/__init__";
import { getEventExperimentCompare } from "@/server/dal/compare";

vi.mock("@/server/auth/__init__", () => ({
  resolveServerSession: vi.fn(),
}));

vi.mock("@/server/dal/compare", () => ({
  getEventExperimentCompare: vi.fn(),
}));

const resolveServerSessionMock = vi.mocked(resolveServerSession);
const getEventExperimentCompareMock = vi.mocked(getEventExperimentCompare);

describe("EventExperimentComparePage", () => {
  beforeEach(() => {
    resolveServerSessionMock.mockReset();
    getEventExperimentCompareMock.mockReset();
    resolveServerSessionMock.mockResolvedValue({
      userId: "reviewer@example.com",
      workspaceId: "00000000-0000-0000-0000-000000000001",
      roles: ["risk_manager"],
      attributes: {},
      bearerToken: null,
    });
  });

  it("renders baseline vs experiment compare sections", async () => {
    getEventExperimentCompareMock.mockResolvedValue({
      compare: {
        eventId: "11111111-1111-1111-1111-111111111111",
        versionId: "22222222-2222-2222-2222-222222222222",
        baselineBranch: { id: "a", name: "Base case", branchKind: "base", branchDepth: 0, probability: 1, confidence: 0.5 },
        experimentBranch: { id: "b", name: "Dollar squeeze what-if", branchKind: "secondary_shock", branchDepth: 1, probability: 0.35, confidence: 0.57 },
        baseline: {
          groupMatrix: [{ groupCode: "macro_fast_money", groupState: "aggressive", T1D: "buy dips", T3D: null, T2W: null, T1M: "fade later" }],
          pricingState: { state: "partially_priced", squeezeRiskScore: 0.71, liquidityFragilityScore: 0.66 },
          marketImpacts: [{ assetKey: "US2Y", horizon: "T1D", heatScore: 0.82, priceDirection: "down" }],
          advice: [],
        },
        experiment: {
          groupMatrix: [{ groupCode: "macro_fast_money", groupState: "squeezed", T1D: "forced covering", T3D: null, T2W: null, T1M: null }],
          pricingState: { state: "unpriced", squeezeRiskScore: 0.92, liquidityFragilityScore: 0.74 },
          marketImpacts: [{ assetKey: "US2Y", horizon: "T1D", heatScore: 0.94, priceDirection: "down" }],
          advice: [{ id: "advice-1", title: "Review experiment branch: Dollar squeeze what-if", outputMode: "research", reviewStatus: "draft", reviewedBy: null, reviewedAt: null }],
        },
        status: { compareReady: true, missingSections: [], message: null },
        summary: [
          "macro_fast_money T1D changed from buy dips to forced covering.",
          "Pricing state changed from partially_priced to unpriced.",
          "Largest market heat change: US2Y moved by 0.12.",
        ],
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await EventExperimentComparePage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
        searchParams: Promise.resolve({ branchId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", versionId: "22222222-2222-2222-2222-222222222222" }),
      }),
    );

    expect(markup).toContain("Experiment comparison");
    expect(markup).toContain("Delta summary");
    expect(markup).toContain("Pricing state changed from partially_priced to unpriced.");
    expect(markup).toContain("Experiment advice");
    expect(markup).toContain("Review experiment branch: Dollar squeeze what-if");
    expect(markup).toContain("Approve");
    expect(markup).toContain("Base case");
    expect(markup).toContain("Dollar squeeze what-if");
    expect(markup).toContain("forced covering");
    expect(markup).toContain("unpriced");
    expect(markup).toContain("US2Y");
  });

  it("renders a no-delta summary message when no material delta exists", async () => {
    getEventExperimentCompareMock.mockResolvedValue({
      compare: {
        eventId: "11111111-1111-1111-1111-111111111111",
        versionId: "22222222-2222-2222-2222-222222222222",
        baselineBranch: { id: "a", name: "Base case", branchKind: "base", branchDepth: 0, probability: 1, confidence: 0.5 },
        experimentBranch: { id: "b", name: "Experiment", branchKind: "secondary_shock", branchDepth: 1, probability: 0.35, confidence: 0.57 },
        baseline: { groupMatrix: [], pricingState: null, marketImpacts: [], advice: [] },
        experiment: { groupMatrix: [], pricingState: null, marketImpacts: [], advice: [] },
        status: { compareReady: true, missingSections: [], message: null },
        summary: ["No material delta detected yet."],
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await EventExperimentComparePage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
        searchParams: Promise.resolve({ branchId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", versionId: "22222222-2222-2222-2222-222222222222" }),
      }),
    );

    expect(markup).toContain("Delta summary");
    expect(markup).toContain("No material delta detected yet.");
  });

  it("renders a compare-not-ready state when branch results are missing", async () => {
    getEventExperimentCompareMock.mockResolvedValue({
      compare: {
        eventId: "11111111-1111-1111-1111-111111111111",
        versionId: "22222222-2222-2222-2222-222222222222",
        baselineBranch: { id: "a", name: "Base case", branchKind: "base", branchDepth: 0, probability: 1, confidence: 0.5 },
        experimentBranch: { id: "b", name: "Dollar squeeze what-if", branchKind: "secondary_shock", branchDepth: 1, probability: 0.35, confidence: 0.57 },
        baseline: { groupMatrix: [], pricingState: null, marketImpacts: [], advice: [] },
        experiment: { groupMatrix: [], pricingState: null, marketImpacts: [], advice: [] },
        status: { compareReady: false, missingSections: ["group_matrix", "pricing_state"], message: "Experiment branch exists, but one or more comparison sections are not ready yet." },
        summary: [],
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await EventExperimentComparePage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
        searchParams: Promise.resolve({ branchId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", versionId: "22222222-2222-2222-2222-222222222222" }),
      }),
    );

    expect(markup).toContain("Comparison not ready");
    expect(markup).toContain("one or more comparison sections are not ready yet");
  });

  it("generates metadata from the experiment branch name with comparison context", async () => {
    getEventExperimentCompareMock.mockResolvedValue({
      compare: {
        eventId: "11111111-1111-1111-1111-111111111111",
        versionId: "22222222-2222-2222-2222-222222222222",
        baselineBranch: { id: "a", name: "Base case", branchKind: "base", branchDepth: 0, probability: 1, confidence: 0.5 },
        experimentBranch: { id: "b", name: "Dollar squeeze what-if", branchKind: "secondary_shock", branchDepth: 1, probability: 0.35, confidence: 0.57 },
        baseline: { groupMatrix: [], pricingState: null, marketImpacts: [], advice: [] },
        experiment: { groupMatrix: [], pricingState: null, marketImpacts: [], advice: [] },
        status: { compareReady: true, missingSections: [], message: null },
        summary: [],
      },
      error: null,
    });

    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
        searchParams: Promise.resolve({
          branchId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
          versionId: "22222222-2222-2222-2222-222222222222",
        }),
      }),
    ).resolves.toEqual({ title: "Dollar squeeze what-if | Experiment comparison" });
  });

  it("returns fallback metadata when query params or compare data are missing and Access denied when unauthenticated", async () => {
    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
        searchParams: Promise.resolve({}),
      }),
    ).resolves.toEqual({ title: "Experiment comparison" });
    expect(getEventExperimentCompareMock).not.toHaveBeenCalled();

    getEventExperimentCompareMock.mockResolvedValueOnce({
      compare: null,
      error: "Experiment comparison is temporarily unavailable.",
    });

    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
        searchParams: Promise.resolve({
          branchId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
          versionId: "22222222-2222-2222-2222-222222222222",
        }),
      }),
    ).resolves.toEqual({ title: "Experiment comparison" });

    getEventExperimentCompareMock.mockReset();
    resolveServerSessionMock.mockResolvedValue(null);

    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
        searchParams: Promise.resolve({
          branchId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
          versionId: "22222222-2222-2222-2222-222222222222",
        }),
      }),
    ).resolves.toEqual({ title: "Access denied" });
    expect(getEventExperimentCompareMock).not.toHaveBeenCalled();
  });
});
