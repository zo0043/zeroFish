import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const { activeRequestCaches, resolveServerSessionMock } = vi.hoisted(() => ({
  activeRequestCaches: new Set<Map<string, unknown>>(),
  resolveServerSessionMock: vi.fn(),
}));

function resetRequestCache() {
  for (const store of activeRequestCaches) {
    store.clear();
  }
}

vi.mock("react", async (importOriginal) => {
  const actual = await importOriginal<typeof import("react")>();

  return {
    ...actual,
    cache<T extends (...args: never[]) => unknown>(fn: T): T {
      type CacheNode = {
        hasValue: boolean;
        value: unknown;
        children: Map<unknown, CacheNode>;
      };

      let root: CacheNode = { hasValue: false, value: undefined, children: new Map() };
      const resetHook = new Map<string, unknown>();
      activeRequestCaches.add(resetHook);

      return ((...args: unknown[]) => {
        if (!resetHook.has("active")) {
          root = { hasValue: false, value: undefined, children: new Map() };
          resetHook.set("active", true);
        }

        let node = root;
        for (const arg of args) {
          let next = node.children.get(arg);
          if (!next) {
            next = { hasValue: false, value: undefined, children: new Map() };
            node.children.set(arg, next);
          }
          node = next;
        }

        if (!node.hasValue) {
          node.value = fn(...(args as never[]));
          node.hasValue = true;
        }

        return node.value;
      }) as unknown as T;
    },
  };
});

vi.mock("@/server/auth/__init__", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/server/auth/__init__")>();
  return {
    ...actual,
    resolveServerSession: (...args: unknown[]) => resolveServerSessionMock(...args),
  };
});

import EventDashboardPage, { generateMetadata as generateDashboardMetadata } from "@/app/events/[eventId]/page";
import EventWorkbenchPage, { generateMetadata as generateWorkbenchMetadata } from "@/app/events/[eventId]/workbench/page";
import EventExperimentComparePage, { generateMetadata as generateCompareMetadata } from "@/app/events/[eventId]/compare/page";
import OperationStatusPage, { generateMetadata as generateOperationMetadata } from "@/app/operations/[operationId]/page";

function createFreshSession() {
  return {
    userId: "reviewer@example.com",
    workspaceId: "00000000-0000-0000-0000-000000000001",
    roles: ["risk_manager"],
    attributes: { desk: "macro" },
    bearerToken: null,
  };
}

describe("request-scoped DAL cache deduplication", () => {
  const originalFetch = globalThis.fetch;

  beforeEach(() => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");
    resetRequestCache();
    resolveServerSessionMock.mockReset();
    // Return a fresh object instance on each call to verify primitive cache keys still deduplicate.
    resolveServerSessionMock.mockImplementation(async () => createFreshSession());
  });

  afterEach(() => {
    globalThis.fetch = originalFetch;
    vi.unstubAllEnvs();
  });

  it("fetches event dashboard once across generateMetadata and EventDashboardPage", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        event: {
          id: "11111111-1111-1111-1111-111111111111",
          title: "Central bank guidance",
          kind: "policy",
          status: "active",
          severity: "high",
          uncertainty_level: "medium",
          primary_region: "US",
          primary_asset_class: "rates",
          updated_at: "2026-03-19T08:30:00Z",
        },
        baseline: {},
        primary_branch: { id: "33333333-3333-3333-3333-333333333333", name: "Base case", probability: 0.8 },
        top_evidence: [],
        last_change_summary: null,
      }),
    });
    globalThis.fetch = fetchMock as typeof fetch;

    const params = Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" });
    const metadata = await generateDashboardMetadata({ params });
    const markup = renderToStaticMarkup(await EventDashboardPage({ params }));

    expect(metadata).toEqual({ title: "Central bank guidance" });
    expect(markup).toContain("Central bank guidance");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("fetches event workbench once across generateMetadata and EventWorkbenchPage", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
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
          compare_context: null,
          children: [],
        },
        group_matrix: [],
        pricing_state: null,
        heatmap: [],
        narratives: [],
        advice_summary: [],
      }),
    });
    globalThis.fetch = fetchMock as typeof fetch;

    const params = Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" });
    const metadata = await generateWorkbenchMetadata({ params });
    const markup = renderToStaticMarkup(await EventWorkbenchPage({ params }));

    expect(metadata).toEqual({ title: "Base case | Event workbench" });
    expect(markup).toContain("Base case");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("fetches experiment compare once across generateMetadata and EventExperimentComparePage", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        event_id: "11111111-1111-1111-1111-111111111111",
        version_id: "22222222-2222-2222-2222-222222222222",
        baseline_branch: { id: "a", name: "Base case", branch_kind: "base", branch_depth: 0, probability: 1, confidence: 0.5 },
        experiment_branch: { id: "b", name: "Dollar squeeze what-if", branch_kind: "secondary_shock", branch_depth: 1, probability: 0.35, confidence: 0.57 },
        baseline: { group_matrix: [], pricing_state: null, market_impacts: [], advice: [] },
        experiment: { group_matrix: [], pricing_state: null, market_impacts: [], advice: [] },
        status: { compare_ready: true, missing_sections: [], message: null },
      }),
    });
    globalThis.fetch = fetchMock as typeof fetch;

    const params = Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" });
    const searchParams = Promise.resolve({
      branchId: "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
      versionId: "22222222-2222-2222-2222-222222222222",
    });
    const metadata = await generateCompareMetadata({ params, searchParams });
    const markup = renderToStaticMarkup(await EventExperimentComparePage({ params, searchParams }));

    expect(metadata).toEqual({ title: "Dollar squeeze what-if | Experiment comparison" });
    expect(markup).toContain("Dollar squeeze what-if");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("fetches operation status once across generateMetadata and OperationStatusPage", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        kind: "event_create",
        target_type: "event",
        target_id: "11111111-1111-1111-1111-111111111111",
        workflow_id: "event-intake:11111111-1111-1111-1111-111111111111",
        status: "running",
        stage: "analysis",
        progress: 40,
        error_code: null,
        error_message: null,
        compare_context: null,
        requested_by: "operator",
        created_at: "2026-03-19T13:00:00Z",
        updated_at: "2026-03-19T13:00:05Z",
      }),
    });
    globalThis.fetch = fetchMock as typeof fetch;

    const params = Promise.resolve({ operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" });
    const metadata = await generateOperationMetadata({ params });
    const markup = renderToStaticMarkup(await OperationStatusPage({ params }));

    expect(metadata).toEqual({ title: "Event create | Operation status" });
    expect(markup).toContain("event create");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});
