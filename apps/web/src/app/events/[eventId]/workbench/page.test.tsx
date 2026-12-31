import React, { type ReactElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

const { redirectMock } = vi.hoisted(() => ({
  redirectMock: vi.fn((path: string) => {
    throw new Error(`REDIRECT:${path}`);
  }),
}));

vi.mock("next/navigation", () => ({
  redirect: redirectMock,
}));

import EventWorkbenchPage from "./page";
import { resolveServerSession } from "@/server/auth/__init__";
import { createExperiment } from "@/server/dal/create-experiment";
import { getEventWorkbench } from "@/server/dal/workbench";

vi.mock("@/server/auth/__init__", () => ({
  resolveServerSession: vi.fn(),
}));

vi.mock("@/server/dal/workbench", () => ({
  getEventWorkbench: vi.fn(),
}));

vi.mock("@/server/dal/create-experiment", () => ({
  createExperiment: vi.fn(),
}));

const getEventWorkbenchMock = vi.mocked(getEventWorkbench);
const createExperimentMock = vi.mocked(createExperiment);
const resolveServerSessionMock = vi.mocked(resolveServerSession);

describe("EventWorkbenchPage", () => {
  beforeEach(() => {
    redirectMock.mockClear();
    getEventWorkbenchMock.mockReset();
    createExperimentMock.mockReset();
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
          {
            id: "77777777-7777-7777-7777-777777777777",
            label: "Policy calming counter-narrative",
            clusterKind: "counter_narrative",
            prominenceScore: 0.41,
            velocityScore: 0.29,
            sourceDiversityScore: 0.62,
            riskFlag: "high_noise",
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
    expect(markup).toContain("Narrative competition");
    expect(markup).toContain("Growth scare narrative");
    expect(markup).toContain("Policy calming counter-narrative");
    expect(markup).toContain("Stay defensive in front-end duration");
    expect(markup).toContain("Current review status");
    expect(markup).toContain("Approve");
    expect(markup).toContain("Reject");
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111/audit"');
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111/compare?branchId=55555555-5555-5555-5555-555555555555&amp;versionId=22222222-2222-2222-2222-222222222222"');
    expect(markup).toContain("Compare Dollar squeeze what-if");
    expect(markup).toContain("Run experiment");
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
          compareContext: null,
          children: [],
        },
        groupMatrix: [],
        pricingState: null,
        heatmap: [],
        narratives: [],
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
    expect(markup).not.toContain("Run experiment");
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

  it("renders experiment field instructions and links redirected field errors with ARIA attributes", async () => {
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
          compareContext: null,
          children: [],
        },
        groupMatrix: [],
        pricingState: null,
        heatmap: [],
        narratives: [],
        adviceSummary: [],
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await EventWorkbenchPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
        searchParams: Promise.resolve({
          experimentError: "Primary branch probability must be a decimal between 0 and 1.",
          experimentField: "branchProbability",
        }),
      }),
    );

    expect(markup).toContain('id="experiment-form-error" role="alert" tabindex="-1"');
    expect(markup).toContain("Primary branch probability must be a decimal between 0 and 1.");
    expect(markup).toContain("Required. Enter a name for this experiment.");
    expect(markup).toContain("Optional. Enter a decimal between 0 and 1 in increments of 0.01.");
    expect(markup).toContain('id="experiment-name"');
    expect(markup).toContain('aria-describedby="experiment-name-hint"');
    expect(markup).toContain('aria-invalid="false"');
    expect(markup).toContain('id="experiment-probability"');
    expect(markup).toContain('aria-describedby="experiment-probability-hint experiment-form-error"');
    expect(markup).toContain('aria-invalid="true"');
  });

  it("redirects with experimentError when launchExperimentAction receives invalid input or API failure", async () => {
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
          compareContext: null,
          children: [],
        },
        groupMatrix: [],
        pricingState: null,
        heatmap: [],
        narratives: [],
        adviceSummary: [],
      },
      error: null,
    });

    const element = await EventWorkbenchPage({
      params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
    });

    const findFormAction = (node: unknown): ((formData: FormData) => Promise<void>) | null => {
      if (!React.isValidElement(node)) {
        return null;
      }
      const el = node as ReactElement<{ action?: (formData: FormData) => Promise<void>; children?: unknown }>;
      if (el.type === "form" && typeof el.props.action === "function") {
        return el.props.action;
      }
      const children = React.Children.toArray(el.props.children as React.ReactNode);
      for (const child of children) {
        const found = findFormAction(child);
        if (found) {
          return found;
        }
      }
      return null;
    };

    const action = findFormAction(element);
    expect(action).not.toBeNull();

    const blankNameData = new FormData();
    blankNameData.set("name", "   ");
    await expect(action!(blankNameData)).rejects.toThrow(
      "REDIRECT:/events/11111111-1111-1111-1111-111111111111/workbench?experimentError=Experiment+name+is+required.&experimentField=name",
    );

    const invalidProbData = new FormData();
    invalidProbData.set("name", "Dollar squeeze");
    invalidProbData.set("branchProbability", "1.5");
    await expect(action!(invalidProbData)).rejects.toThrow(
      "REDIRECT:/events/11111111-1111-1111-1111-111111111111/workbench?experimentError=Primary+branch+probability+must+be+a+decimal+between+0+and+1.&experimentField=branchProbability",
    );

    createExperimentMock.mockResolvedValue({
      eventId: null,
      operationId: null,
      error: "Unable to launch the experiment right now.",
    });
    const apiFailData = new FormData();
    apiFailData.set("name", "Dollar squeeze");
    apiFailData.set("branchProbability", "0.5");
    await expect(action!(apiFailData)).rejects.toThrow(
      "REDIRECT:/events/11111111-1111-1111-1111-111111111111/workbench?experimentError=Unable+to+launch+the+experiment+right+now.",
    );

    createExperimentMock.mockResolvedValue({
      eventId: "11111111-1111-1111-1111-111111111111",
      operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
      error: null,
    });
    await expect(action!(apiFailData)).rejects.toThrow(
      "REDIRECT:/operations/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
    );
  });
});
