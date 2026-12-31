import { cache } from "react";

import { resolveServerSessionInput, type ServerSession, withSessionHeaders } from "@/server/auth/__init__";
import {
  deserializeSessionCacheKey,
  serializeSessionCacheKey,
  type SerializedSessionCacheKey,
} from "@/server/dal/session-cache-key";

type CompareBranchPayload = {
  id: string;
  name: string;
  branch_kind: string;
  branch_depth: number;
  probability: number | null;
  confidence: number | null;
};

type ComparePayload = {
  event_id: string;
  version_id: string;
  baseline_branch: CompareBranchPayload;
  experiment_branch: CompareBranchPayload;
  baseline: {
    group_matrix: Array<{ group_code: string; group_state: string | null; T1D: string | null; T3D: string | null; T2W: string | null; T1M: string | null }>;
    pricing_state: { state: string; squeeze_risk_score?: number | null; liquidity_fragility_score?: number | null } | null;
    market_impacts: Array<{ asset_key: string; horizon: string; heat_score: number | null; price_direction: string }>;
    advice: Array<{ id: string; title: string; output_mode: string; review_status: string; reviewed_by?: string | null; reviewed_at?: string | null }>;
  };
  experiment: {
    group_matrix: Array<{ group_code: string; group_state: string | null; T1D: string | null; T3D: string | null; T2W: string | null; T1M: string | null }>;
    pricing_state: { state: string; squeeze_risk_score?: number | null; liquidity_fragility_score?: number | null } | null;
    market_impacts: Array<{ asset_key: string; horizon: string; heat_score: number | null; price_direction: string }>;
    advice: Array<{ id: string; title: string; output_mode: string; review_status: string; reviewed_by?: string | null; reviewed_at?: string | null }>;
  };
  status: {
    compare_ready: boolean;
    missing_sections: string[];
    message: string | null;
  };
};

export type EventExperimentCompareViewModel = {
  eventId: string;
  versionId: string;
  baselineBranch: { id: string; name: string; branchKind: string; branchDepth: number; probability: number | null; confidence: number | null };
  experimentBranch: { id: string; name: string; branchKind: string; branchDepth: number; probability: number | null; confidence: number | null };
  baseline: {
    groupMatrix: Array<{ groupCode: string; groupState: string | null; T1D: string | null; T3D: string | null; T2W: string | null; T1M: string | null }>;
    pricingState: { state: string; squeezeRiskScore: number | null; liquidityFragilityScore: number | null } | null;
    marketImpacts: Array<{ assetKey: string; horizon: string; heatScore: number | null; priceDirection: string }>;
    advice: Array<{ id: string; title: string; outputMode: string; reviewStatus: string; reviewedBy: string | null; reviewedAt: string | null }>;
  };
  experiment: {
    groupMatrix: Array<{ groupCode: string; groupState: string | null; T1D: string | null; T3D: string | null; T2W: string | null; T1M: string | null }>;
    pricingState: { state: string; squeezeRiskScore: number | null; liquidityFragilityScore: number | null } | null;
    marketImpacts: Array<{ assetKey: string; horizon: string; heatScore: number | null; priceDirection: string }>;
    advice: Array<{ id: string; title: string; outputMode: string; reviewStatus: string; reviewedBy: string | null; reviewedAt: string | null }>;
  };
  status: { compareReady: boolean; missingSections: string[]; message: string | null };
  summary: string[];
};

export type EventExperimentCompareFeed = {
  compare: EventExperimentCompareViewModel | null;
  error: string | null;
};

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

function normalizeSide(side: ComparePayload["baseline"]) {
  return {
    groupMatrix: side.group_matrix.map((row) => ({
      groupCode: row.group_code,
      groupState: row.group_state,
      T1D: row.T1D,
      T3D: row.T3D,
      T2W: row.T2W,
      T1M: row.T1M,
    })),
    pricingState: side.pricing_state
      ? {
          state: side.pricing_state.state,
          squeezeRiskScore: side.pricing_state.squeeze_risk_score ?? null,
          liquidityFragilityScore: side.pricing_state.liquidity_fragility_score ?? null,
        }
      : null,
    marketImpacts: side.market_impacts.map((item) => ({
      assetKey: item.asset_key,
      horizon: item.horizon,
      heatScore: item.heat_score,
      priceDirection: item.price_direction,
    })),
    advice: side.advice.map((item) => ({
      id: item.id,
      title: item.title,
      outputMode: item.output_mode,
      reviewStatus: item.review_status,
      reviewedBy: item.reviewed_by ?? null,
      reviewedAt: item.reviewed_at ?? null,
    })),
  };
}

function buildSummary(compare: Omit<EventExperimentCompareViewModel, "summary">): string[] {
  if (!compare.status.compareReady) {
    return [];
  }

  const summary: string[] = [];
  const baselineGroups = new Map(compare.baseline.groupMatrix.map((row) => [row.groupCode, row]));
  const experimentGroups = new Map(compare.experiment.groupMatrix.map((row) => [row.groupCode, row]));
  for (const [groupCode, experimentRow] of experimentGroups.entries()) {
    const baselineRow = baselineGroups.get(groupCode);
    if (!baselineRow) {
      continue;
    }
    if ((baselineRow.T1D ?? null) !== (experimentRow.T1D ?? null)) {
      summary.push(`${groupCode} T1D changed from ${baselineRow.T1D ?? "none"} to ${experimentRow.T1D ?? "none"}.`);
    }
  }

  if ((compare.baseline.pricingState?.state ?? null) !== (compare.experiment.pricingState?.state ?? null)) {
    summary.push(
      `Pricing state changed from ${compare.baseline.pricingState?.state ?? "unavailable"} to ${compare.experiment.pricingState?.state ?? "unavailable"}.`,
    );
  }

  const baselineMarket = new Map(compare.baseline.marketImpacts.map((item) => [`${item.assetKey}:${item.horizon}`, item]));
  let maxDelta: { assetKey: string; delta: number } | null = null;
  for (const experimentItem of compare.experiment.marketImpacts) {
    const baselineItem = baselineMarket.get(`${experimentItem.assetKey}:${experimentItem.horizon}`);
    if (!baselineItem || baselineItem.heatScore == null || experimentItem.heatScore == null) {
      continue;
    }
    const delta = Math.abs(experimentItem.heatScore - baselineItem.heatScore);
    if (delta > 0 && (!maxDelta || delta > maxDelta.delta)) {
      maxDelta = { assetKey: experimentItem.assetKey, delta };
    }
  }
  if (maxDelta) {
    summary.push(`Largest market heat change: ${maxDelta.assetKey} moved by ${maxDelta.delta.toFixed(2)}.`);
  }

  return summary.length > 0 ? summary : ["No material delta detected yet."];
}

function normalizeCompare(payload: ComparePayload): EventExperimentCompareViewModel {
  const normalized = {
    eventId: payload.event_id,
    versionId: payload.version_id,
    baselineBranch: {
      id: payload.baseline_branch.id,
      name: payload.baseline_branch.name,
      branchKind: payload.baseline_branch.branch_kind,
      branchDepth: payload.baseline_branch.branch_depth,
      probability: payload.baseline_branch.probability,
      confidence: payload.baseline_branch.confidence,
    },
    experimentBranch: {
      id: payload.experiment_branch.id,
      name: payload.experiment_branch.name,
      branchKind: payload.experiment_branch.branch_kind,
      branchDepth: payload.experiment_branch.branch_depth,
      probability: payload.experiment_branch.probability,
      confidence: payload.experiment_branch.confidence,
    },
    baseline: normalizeSide(payload.baseline),
    experiment: normalizeSide(payload.experiment),
    status: {
      compareReady: payload.status.compare_ready,
      missingSections: payload.status.missing_sections,
      message: payload.status.message,
    },
  };
  return {
    ...normalized,
    summary: buildSummary(normalized),
  };
}

const loadEventExperimentCompare = cache(
  async (
    eventId: string,
    branchId: string,
    versionId: string,
    sessionKey: SerializedSessionCacheKey,
    resolvedBaseUrl: string,
    fetchImpl: typeof fetch,
  ): Promise<EventExperimentCompareFeed> => {
    const currentSession = await resolveServerSessionInput(deserializeSessionCacheKey(sessionKey));
    if (!currentSession) {
      return { compare: null, error: "Experiment comparison is temporarily unavailable." };
    }

    const url = new URL(`/api/v1/events/${eventId}/compare`, resolvedBaseUrl);
    url.searchParams.set("branch_id", branchId);
    url.searchParams.set("version_id", versionId);

    try {
      const response = await fetchImpl(url.toString(), {
        cache: "no-store",
        headers: withSessionHeaders(currentSession, { Accept: "application/json" }),
      });
      if (!response.ok) {
        return { compare: null, error: "Experiment comparison is temporarily unavailable." };
      }

      const payload = (await response.json()) as ComparePayload;
      return { compare: normalizeCompare(payload), error: null };
    } catch {
      return { compare: null, error: "Experiment comparison is temporarily unavailable." };
    }
  },
);

export async function getEventExperimentCompare({
  eventId,
  branchId,
  versionId,
  session,
  fetchImpl = fetch,
  baseUrl,
}: {
  eventId: string;
  branchId: string;
  versionId: string;
  session?: ServerSession | null;
  fetchImpl?: typeof fetch;
  baseUrl?: string;
}): Promise<EventExperimentCompareFeed> {
  return loadEventExperimentCompare(
    eventId,
    branchId,
    versionId,
    serializeSessionCacheKey(session),
    resolveApiBaseUrl(baseUrl),
    fetchImpl,
  );
}
