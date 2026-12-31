import { cache } from "react";

import { resolveServerSessionInput, type ServerSession, withSessionHeaders } from "@/server/auth/__init__";
import {
  deserializeSessionCacheKey,
  serializeSessionCacheKey,
  type SerializedSessionCacheKey,
} from "@/server/dal/session-cache-key";

type EventDashboardResponse = {
  event: {
    id: string;
    title: string;
    kind: string;
    status: string;
    severity: string;
    uncertainty_level: string;
    primary_region: string | null;
    primary_asset_class: string | null;
    updated_at: string;
  };
  baseline: {
    macro_regime?: string;
    expectation_gap?: number;
    crowding_score?: number;
    liquidity_score?: number;
    pricing_state_hint?: string;
  };
  primary_branch: {
    id?: string | null;
    name?: string | null;
    probability?: number | null;
  };
  top_evidence: Array<{
    id: string;
    source_type: string;
    title?: string | null;
    published_at?: string | null;
    credibility_score: number;
  }>;
  last_change_summary?: string | null;
};

type EventResourceResponse = {
  id: string;
  title: string;
  kind: string;
  status: string;
  severity: string;
  uncertainty_level: string;
  started_at: string | null;
  primary_region: string | null;
  primary_asset_class: string | null;
  updated_at: string;
};

export type EventDashboardViewModel = {
  event: {
    id: string;
    title: string;
    kind: string;
    status: string;
    severity: string;
    uncertaintyLevel: string;
    primaryRegion: string | null;
    primaryAssetClass: string | null;
    updatedAt: string;
  };
  baseline: {
    macroRegime: string | null;
    expectationGap: number | null;
    crowdingScore: number | null;
    liquidityScore: number | null;
    pricingStateHint: string | null;
  };
  primaryBranch: {
    id: string | null;
    name: string | null;
    probability: number | null;
  };
  topEvidence: Array<{
    id: string;
    sourceType: string;
    title: string | null;
    publishedAt: string | null;
    credibilityScore: number;
  }>;
  lastChangeSummary: string | null;
};

export type EventDashboardFeed = {
  dashboard: EventDashboardViewModel | null;
  bootstrap: {
    id: string;
    title: string;
    kind: string;
    status: string;
    severity: string;
    uncertaintyLevel: string;
    startedAt: string | null;
    primaryRegion: string | null;
    primaryAssetClass: string | null;
    updatedAt: string;
  } | null;
  error: string | null;
};

type GetEventDashboardOptions = {
  eventId: string;
  session?: ServerSession | null;
  fetchImpl?: typeof fetch;
  baseUrl?: string;
};

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

function normalizeDashboard(payload: EventDashboardResponse): EventDashboardViewModel {
  return {
    event: {
      id: payload.event.id,
      title: payload.event.title,
      kind: payload.event.kind,
      status: payload.event.status,
      severity: payload.event.severity,
      uncertaintyLevel: payload.event.uncertainty_level,
      primaryRegion: payload.event.primary_region,
      primaryAssetClass: payload.event.primary_asset_class,
      updatedAt: payload.event.updated_at,
    },
    baseline: {
      macroRegime: payload.baseline.macro_regime ?? null,
      expectationGap: payload.baseline.expectation_gap ?? null,
      crowdingScore: payload.baseline.crowding_score ?? null,
      liquidityScore: payload.baseline.liquidity_score ?? null,
      pricingStateHint: payload.baseline.pricing_state_hint ?? null,
    },
    primaryBranch: {
      id: payload.primary_branch.id ?? null,
      name: payload.primary_branch.name ?? null,
      probability: payload.primary_branch.probability ?? null,
    },
    topEvidence: payload.top_evidence.map((item) => ({
      id: item.id,
      sourceType: item.source_type,
      title: item.title ?? null,
      publishedAt: item.published_at ?? null,
      credibilityScore: item.credibility_score,
    })),
    lastChangeSummary: payload.last_change_summary ?? null,
  };
}

function normalizeBootstrap(payload: EventResourceResponse) {
  return {
    id: payload.id,
    title: payload.title,
    kind: payload.kind,
    status: payload.status,
    severity: payload.severity,
    uncertaintyLevel: payload.uncertainty_level,
    startedAt: payload.started_at,
    primaryRegion: payload.primary_region,
    primaryAssetClass: payload.primary_asset_class,
    updatedAt: payload.updated_at,
  };
}

const loadEventDashboard = cache(
  async (
    eventId: string,
    sessionKey: SerializedSessionCacheKey,
    resolvedBaseUrl: string,
    fetchImpl: typeof fetch,
  ): Promise<EventDashboardFeed> => {
    const currentSession = await resolveServerSessionInput(deserializeSessionCacheKey(sessionKey));
    if (!currentSession) {
      return {
        dashboard: null,
        bootstrap: null,
        error: "Event dashboard is temporarily unavailable.",
      };
    }

    const url = new URL(`/api/v1/events/${eventId}/dashboard`, resolvedBaseUrl);

    try {
      const response = await fetchImpl(url.toString(), {
        cache: "no-store",
        headers: withSessionHeaders(currentSession, {
          Accept: "application/json",
        }),
      });

      if (!response.ok) {
        const eventResponse = await fetchImpl(new URL(`/api/v1/events/${eventId}`, resolvedBaseUrl).toString(), {
          cache: "no-store",
          headers: withSessionHeaders(currentSession, {
            Accept: "application/json",
          }),
        });

        if (eventResponse.ok) {
          const eventPayload = (await eventResponse.json()) as EventResourceResponse;
          return {
            dashboard: null,
            bootstrap: normalizeBootstrap(eventPayload),
            error: null,
          };
        }

        return {
          dashboard: null,
          bootstrap: null,
          error: "Event dashboard is temporarily unavailable.",
        };
      }

      const payload = (await response.json()) as EventDashboardResponse;
      return {
        dashboard: normalizeDashboard(payload),
        bootstrap: null,
        error: null,
      };
    } catch {
      return {
        dashboard: null,
        bootstrap: null,
        error: "Event dashboard is temporarily unavailable.",
      };
    }
  },
);

export async function getEventDashboard({
  eventId,
  session,
  fetchImpl = fetch,
  baseUrl,
}: GetEventDashboardOptions): Promise<EventDashboardFeed> {
  return loadEventDashboard(
    eventId,
    serializeSessionCacheKey(session),
    resolveApiBaseUrl(baseUrl),
    fetchImpl,
  );
}
