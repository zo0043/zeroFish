import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

import EventDashboardPage, { generateMetadata } from "./page";
import { resolveServerSession } from "@/server/auth/__init__";
import { getEventDashboard } from "@/server/dal/dashboard";

vi.mock("@/server/auth/__init__", () => ({
  resolveServerSession: vi.fn(),
}));

vi.mock("@/server/dal/dashboard", () => ({
  getEventDashboard: vi.fn(),
}));

const getEventDashboardMock = vi.mocked(getEventDashboard);
const resolveServerSessionMock = vi.mocked(resolveServerSession);

describe("EventDashboardPage", () => {
  beforeEach(() => {
    getEventDashboardMock.mockReset();
    resolveServerSessionMock.mockReset();
    resolveServerSessionMock.mockResolvedValue({
      userId: "reviewer@example.com",
      workspaceId: "00000000-0000-0000-0000-000000000001",
      roles: ["risk_manager"],
      attributes: {},
      bearerToken: null,
    });
  });

  it("renders the unauthorized boundary when the session is missing", async () => {
    resolveServerSessionMock.mockResolvedValue(null);

    const markup = renderToStaticMarkup(
      await EventDashboardPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).toContain("Access denied");
    expect(getEventDashboardMock).not.toHaveBeenCalled();
  });

  it("renders the event dashboard snapshot", async () => {
    getEventDashboardMock.mockResolvedValue({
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

    const markup = renderToStaticMarkup(
      await EventDashboardPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).toContain("Event dashboard");
    expect(markup).toContain("Cross-border liquidity shock");
    expect(markup).toContain("Base case");
    expect(markup).toContain("Central bank press conference");
    expect(markup).toContain("Projection refreshed from the latest baseline snapshot");
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111/workbench"');
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111/audit"');
  });

  it("does not render the audit link when the session lacks audit permission", async () => {
    resolveServerSessionMock.mockResolvedValue({
      userId: "reviewer@example.com",
      workspaceId: "00000000-0000-0000-0000-000000000001",
      roles: ["portfolio_manager"],
      attributes: {},
      bearerToken: null,
    });
    getEventDashboardMock.mockResolvedValue({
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
        topEvidence: [],
        lastChangeSummary: null,
      },
      bootstrap: null,
      error: null,
    });

    const markup = renderToStaticMarkup(
      await EventDashboardPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).not.toContain('href="/events/11111111-1111-1111-1111-111111111111/audit"');
  });

  it("renders a recoverable error state when the dashboard cannot be loaded", async () => {
    getEventDashboardMock.mockResolvedValue({
      dashboard: null,
      bootstrap: null,
      error: "Event dashboard is temporarily unavailable.",
    });

    const markup = renderToStaticMarkup(
      await EventDashboardPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).toContain("Event dashboard is temporarily unavailable.");
    expect(markup).toContain("Return to live events");
  });

  it("renders a bootstrap state when projections are not ready yet", async () => {
    getEventDashboardMock.mockResolvedValue({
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

    const markup = renderToStaticMarkup(
      await EventDashboardPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).toContain("Cross-border liquidity shock");
    expect(markup).toContain("Analysis is bootstrapping");
    expect(markup).toContain("Dashboard projection is still being prepared");
    expect(markup).toContain("rates");
  });

  it("generates metadata from the dashboard event title", async () => {
    getEventDashboardMock.mockResolvedValue({
      dashboard: {
        event: {
          id: "11111111-1111-1111-1111-111111111111",
          title: "Central bank guidance",
          kind: "policy",
          status: "active",
          severity: "high",
          uncertaintyLevel: "medium",
          primaryRegion: "US",
          primaryAssetClass: "rates",
          updatedAt: "2026-03-19T08:30:00Z",
        },
        baseline: {
          macroRegime: null,
          expectationGap: null,
          crowdingScore: null,
          liquidityScore: null,
          pricingStateHint: null,
        },
        primaryBranch: { id: null, name: null, probability: null },
        topEvidence: [],
        lastChangeSummary: null,
      },
      bootstrap: null,
      error: null,
    });

    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    ).resolves.toEqual({ title: "Central bank guidance" });
  });

  it("generates metadata from bootstrap title and falls back when unavailable", async () => {
    getEventDashboardMock.mockResolvedValueOnce({
      dashboard: null,
      bootstrap: {
        id: "11111111-1111-1111-1111-111111111111",
        title: "Cross-border liquidity shock",
        kind: "geopolitical",
        status: "active",
        severity: "critical",
        uncertaintyLevel: "high",
        startedAt: null,
        primaryRegion: null,
        primaryAssetClass: null,
        updatedAt: "2026-03-19T08:30:00Z",
      },
      error: null,
    });

    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    ).resolves.toEqual({ title: "Cross-border liquidity shock" });

    getEventDashboardMock.mockResolvedValueOnce({
      dashboard: null,
      bootstrap: null,
      error: "Event dashboard is temporarily unavailable.",
    });

    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    ).resolves.toEqual({ title: "Event dashboard" });
  });

  it("returns Access denied metadata without calling DAL when unauthenticated", async () => {
    resolveServerSessionMock.mockResolvedValue(null);

    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    ).resolves.toEqual({ title: "Access denied" });

    expect(getEventDashboardMock).not.toHaveBeenCalled();
  });
});
