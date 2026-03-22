import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

import EventWorkbenchPage from "./page";
import { resolveServerSession } from "@/server/auth/__init__";
import { getEventWorkbench } from "@/server/dal/workbench";

vi.mock("@/server/auth/__init__", () => ({
  resolveServerSession: vi.fn(),
}));

vi.mock("@/server/dal/workbench", () => ({
  getEventWorkbench: vi.fn(),
}));

const getEventWorkbenchMock = vi.mocked(getEventWorkbench);
const resolveServerSessionMock = vi.mocked(resolveServerSession);

describe("EventWorkbenchPage", () => {
  beforeEach(() => {
    getEventWorkbenchMock.mockReset();
    resolveServerSessionMock.mockReset();
    resolveServerSessionMock.mockResolvedValue({
      userId: "reviewer@example.com",
      workspaceId: "00000000-0000-0000-0000-000000000001",
      roles: ["risk_manager"],
      attributes: {},
      bearerToken: null,
    });
  });

  it("renders the workbench summary for an event", async () => {
    getEventWorkbenchMock.mockResolvedValue({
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
            outputMode: "research",
            reviewedBy: null,
            reviewedAt: null,
          },
        ],
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await EventWorkbenchPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).toContain("Event workbench");
    expect(markup).toContain("Base case");
    expect(markup).toContain("buy dips");
    expect(markup).toContain("US2Y");
    expect(markup).toContain("Stay defensive in front-end duration");
    expect(markup).toContain("Current review status");
    expect(markup).toContain("Approve");
    expect(markup).toContain("Reject");
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111/audit"');
  });

  it("hides approval controls when the current session cannot review advice", async () => {
    resolveServerSessionMock.mockResolvedValue({
      userId: "auditor@example.com",
      workspaceId: "00000000-0000-0000-0000-000000000001",
      roles: ["auditor"],
      attributes: {},
      bearerToken: null,
    });

    getEventWorkbenchMock.mockResolvedValue({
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
        groupMatrix: [],
        pricingState: null,
        heatmap: [],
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

    const markup = renderToStaticMarkup(
      await EventWorkbenchPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).not.toContain("Approve");
    expect(markup).not.toContain("Reject");
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111/audit"');
  });

  it("renders a recoverable error state when the workbench cannot be loaded", async () => {
    getEventWorkbenchMock.mockResolvedValue({
      workbench: null,
      error: "Event workbench is temporarily unavailable.",
    });

    const markup = renderToStaticMarkup(
      await EventWorkbenchPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).toContain("Event workbench is temporarily unavailable.");
    expect(markup).toContain("Return to dashboard");
  });
});
