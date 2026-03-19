type EventWorkbenchResponse = {
  event_id: string;
  version_id: string;
  branch_tree: {
    id: string;
    name: string;
    branch_kind: string;
    branch_depth: number;
    is_primary: boolean;
    is_active: boolean;
    probability: number | null;
    confidence: number | null;
    children: Array<unknown>;
  };
  group_matrix: Array<{
    group_code: string;
    group_state: string | null;
    T1D: string | null;
    T3D: string | null;
    T2W: string | null;
    T1M: string | null;
  }>;
  pricing_state: {
    state: string;
    squeeze_risk_score?: number | null;
    liquidity_fragility_score?: number | null;
  } | null;
  heatmap: Array<{
    asset_key: string;
    horizon: string;
    heat_score: number | null;
    price_direction: string;
  }>;
  advice_summary: Array<{
    id: string;
    type: string;
    title: string;
    confidence: number;
    review_status: string;
  }>;
};

export type EventWorkbenchViewModel = {
  eventId: string;
  versionId: string;
  branchTree: {
    id: string;
    name: string;
    branchKind: string;
    branchDepth: number;
    isPrimary: boolean;
    isActive: boolean;
    probability: number | null;
    confidence: number | null;
    children: Array<unknown>;
  };
  groupMatrix: Array<{
    groupCode: string;
    groupState: string | null;
    T1D: string | null;
    T3D: string | null;
    T2W: string | null;
    T1M: string | null;
  }>;
  pricingState: {
    state: string;
    squeezeRiskScore: number | null;
    liquidityFragilityScore: number | null;
  } | null;
  heatmap: Array<{
    assetKey: string;
    horizon: string;
    heatScore: number | null;
    priceDirection: string;
  }>;
  adviceSummary: Array<{
    id: string;
    type: string;
    title: string;
    confidence: number;
    reviewStatus: string;
  }>;
};

export type EventWorkbenchFeed = {
  workbench: EventWorkbenchViewModel | null;
  error: string | null;
};

type GetEventWorkbenchOptions = {
  eventId: string;
  fetchImpl?: typeof fetch;
  baseUrl?: string;
};

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

function normalizeWorkbench(payload: EventWorkbenchResponse): EventWorkbenchViewModel {
  return {
    eventId: payload.event_id,
    versionId: payload.version_id,
    branchTree: {
      id: payload.branch_tree.id,
      name: payload.branch_tree.name,
      branchKind: payload.branch_tree.branch_kind,
      branchDepth: payload.branch_tree.branch_depth,
      isPrimary: payload.branch_tree.is_primary,
      isActive: payload.branch_tree.is_active,
      probability: payload.branch_tree.probability,
      confidence: payload.branch_tree.confidence,
      children: payload.branch_tree.children,
    },
    groupMatrix: payload.group_matrix.map((row) => ({
      groupCode: row.group_code,
      groupState: row.group_state,
      T1D: row.T1D,
      T3D: row.T3D,
      T2W: row.T2W,
      T1M: row.T1M,
    })),
    pricingState: payload.pricing_state
      ? {
          state: payload.pricing_state.state,
          squeezeRiskScore: payload.pricing_state.squeeze_risk_score ?? null,
          liquidityFragilityScore: payload.pricing_state.liquidity_fragility_score ?? null,
        }
      : null,
    heatmap: payload.heatmap.map((item) => ({
      assetKey: item.asset_key,
      horizon: item.horizon,
      heatScore: item.heat_score,
      priceDirection: item.price_direction,
    })),
    adviceSummary: payload.advice_summary.map((item) => ({
      id: item.id,
      type: item.type,
      title: item.title,
      confidence: item.confidence,
      reviewStatus: item.review_status,
    })),
  };
}

export async function getEventWorkbench({
  eventId,
  fetchImpl = fetch,
  baseUrl,
}: GetEventWorkbenchOptions): Promise<EventWorkbenchFeed> {
  const url = new URL(`/api/v1/events/${eventId}/workbench`, resolveApiBaseUrl(baseUrl));

  try {
    const response = await fetchImpl(url.toString(), {
      cache: "no-store",
      headers: {
        Accept: "application/json",
      },
    });

    if (!response.ok) {
      return {
        workbench: null,
        error: "Event workbench is temporarily unavailable.",
      };
    }

    const payload = (await response.json()) as EventWorkbenchResponse;
    return {
      workbench: normalizeWorkbench(payload),
      error: null,
    };
  } catch {
    return {
      workbench: null,
      error: "Event workbench is temporarily unavailable.",
    };
  }
}
