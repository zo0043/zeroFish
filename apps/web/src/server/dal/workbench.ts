import { cache } from "react";

import {
  canReviewAdvice,
  resolveServerSessionInput,
  type ServerSession,
  withSessionHeaders,
} from "@/server/auth/__init__";
import {
  deserializeSessionCacheKey,
  serializeSessionCacheKey,
  type SerializedSessionCacheKey,
} from "@/server/dal/session-cache-key";

type EventWorkbenchResponse = {
  event_id: string;
  version_id: string;
  branch_tree: WorkbenchBranchTreePayload;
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
  narratives: Array<{
    id: string;
    label: string;
    cluster_kind: string;
    prominence_score: number;
    velocity_score: number;
    source_diversity_score: number;
    risk_flag: string;
  }>;
  advice_summary: Array<{
    id: string;
    type: string;
    title: string;
    confidence: number;
    review_status: string;
  }>;
};

type AdviceListResponse = {
  items: Array<{
    id: string;
    output_mode?: string | null;
    review_status: string;
    reviewed_by?: string | null;
    reviewed_at?: string | null;
  }>;
};

type AdviceReviewResponse = {
  id: string;
  review_status: string;
  reviewed_by?: string | null;
  reviewed_at?: string | null;
};

type WorkbenchBranchTreePayload = {
  id: string;
  name: string;
  branch_kind: string;
  branch_depth: number;
  is_primary: boolean;
  is_active: boolean;
  probability: number | null;
  confidence: number | null;
  compare_context?: {
    branch_id: string;
    version_id: string;
  } | null;
  children: WorkbenchBranchTreePayload[];
};

export type WorkbenchBranchTreeViewModel = {
  id: string;
  name: string;
  branchKind: string;
  branchDepth: number;
  isPrimary: boolean;
  isActive: boolean;
  probability: number | null;
  confidence: number | null;
  compareContext: {
    branchId: string;
    versionId: string;
  } | null;
  children: WorkbenchBranchTreeViewModel[];
};

export type EventWorkbenchViewModel = {
  eventId: string;
  versionId: string;
  branchTree: WorkbenchBranchTreeViewModel;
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
  narratives: Array<{
    id: string;
    label: string;
    clusterKind: string;
    prominenceScore: number;
    velocityScore: number;
    sourceDiversityScore: number;
    riskFlag: string;
  }>;
  adviceSummary: Array<{
    id: string;
    type: string;
    title: string;
    confidence: number;
    reviewStatus: string;
    outputMode: string | null;
    reviewedBy: string | null;
    reviewedAt: string | null;
  }>;
};

export type EventWorkbenchFeed = {
  workbench: EventWorkbenchViewModel | null;
  error: string | null;
};

type GetEventWorkbenchOptions = {
  eventId: string;
  session?: ServerSession | null;
  fetchImpl?: typeof fetch;
  baseUrl?: string;
};

export type AdviceReviewSnapshot = {
  id: string;
  reviewStatus: string;
  reviewedBy: string | null;
  reviewedAt: string | null;
};

export type AdviceReviewActionResult = {
  advice: AdviceReviewSnapshot | null;
  error: string | null;
};

type ApproveAdviceReviewOptions = {
  adviceId: string;
  outputMode: string;
  session?: ServerSession | null;
  fetchImpl?: typeof fetch;
  baseUrl?: string;
};

type RejectAdviceReviewOptions = {
  adviceId: string;
  reason: string;
  session?: ServerSession | null;
  fetchImpl?: typeof fetch;
  baseUrl?: string;
};

const REVIEW_ERROR_MESSAGE = "Unable to review the advice right now.";

function resolveApiBaseUrl(baseUrl?: string) {
  return baseUrl ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

function normalizeReviewSnapshot(payload: AdviceReviewResponse): AdviceReviewSnapshot {
  return {
    id: payload.id,
    reviewStatus: payload.review_status,
    reviewedBy: payload.reviewed_by ?? null,
    reviewedAt: payload.reviewed_at ?? null,
  };
}

async function listAdviceReviewDetails({
  eventId,
  versionId,
  session,
  fetchImpl,
  baseUrl,
}: {
  eventId: string;
  versionId: string;
  session: ServerSession;
  fetchImpl: typeof fetch;
  baseUrl?: string;
}): Promise<Map<string, { outputMode: string | null; reviewedBy: string | null; reviewedAt: string | null }>> {
  const url = new URL(`/api/v1/events/${eventId}/advice`, resolveApiBaseUrl(baseUrl));
  url.searchParams.set("version_id", versionId);

  try {
    const response = await fetchImpl(url.toString(), {
      cache: "no-store",
      headers: withSessionHeaders(session, {
        Accept: "application/json",
      }),
    });

    if (!response.ok) {
      return new Map();
    }

    const payload = (await response.json()) as AdviceListResponse;
    return new Map(
      payload.items.map((item) => [
        item.id,
        {
          outputMode: item.output_mode ?? null,
          reviewedBy: item.reviewed_by ?? null,
          reviewedAt: item.reviewed_at ?? null,
        },
      ]),
    );
  } catch {
    return new Map();
  }
}

function normalizeWorkbench(
  payload: EventWorkbenchResponse,
  adviceReviewDetails: Map<string, { outputMode: string | null; reviewedBy: string | null; reviewedAt: string | null }>,
): EventWorkbenchViewModel {
  const normalizeBranchTree = (branch: WorkbenchBranchTreePayload): WorkbenchBranchTreeViewModel => ({
    id: branch.id,
    name: branch.name,
    branchKind: branch.branch_kind,
    branchDepth: branch.branch_depth,
    isPrimary: branch.is_primary,
    isActive: branch.is_active,
    probability: branch.probability,
    confidence: branch.confidence,
    compareContext: branch.compare_context
      ? {
          branchId: branch.compare_context.branch_id,
          versionId: branch.compare_context.version_id,
        }
      : null,
    children: branch.children.map(normalizeBranchTree),
  });

  return {
    eventId: payload.event_id,
    versionId: payload.version_id,
    branchTree: normalizeBranchTree(payload.branch_tree),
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
    narratives: payload.narratives.map((item) => ({
      id: item.id,
      label: item.label,
      clusterKind: item.cluster_kind,
      prominenceScore: item.prominence_score,
      velocityScore: item.velocity_score,
      sourceDiversityScore: item.source_diversity_score,
      riskFlag: item.risk_flag,
    })),
    adviceSummary: payload.advice_summary.map((item) => {
      const reviewDetails = adviceReviewDetails.get(item.id);

      return {
        id: item.id,
        type: item.type,
        title: item.title,
        confidence: item.confidence,
        reviewStatus: item.review_status,
        outputMode: reviewDetails?.outputMode ?? null,
        reviewedBy: reviewDetails?.reviewedBy ?? null,
        reviewedAt: reviewDetails?.reviewedAt ?? null,
      };
    }),
  };
}

const loadEventWorkbench = cache(
  async (
    eventId: string,
    sessionKey: SerializedSessionCacheKey,
    resolvedBaseUrl: string,
    fetchImpl: typeof fetch,
  ): Promise<EventWorkbenchFeed> => {
    const currentSession = await resolveServerSessionInput(deserializeSessionCacheKey(sessionKey));
    if (!currentSession) {
      return {
        workbench: null,
        error: "Event workbench is temporarily unavailable.",
      };
    }

    const url = new URL(`/api/v1/events/${eventId}/workbench`, resolvedBaseUrl);

    try {
      const response = await fetchImpl(url.toString(), {
        cache: "no-store",
        headers: withSessionHeaders(currentSession, {
          Accept: "application/json",
        }),
      });

      if (!response.ok) {
        return {
          workbench: null,
          error: "Event workbench is temporarily unavailable.",
        };
      }

      const payload = (await response.json()) as EventWorkbenchResponse;
      const adviceReviewDetails =
        payload.advice_summary.length > 0
          ? await listAdviceReviewDetails({
              eventId,
              versionId: payload.version_id,
              session: currentSession,
              fetchImpl,
              baseUrl: resolvedBaseUrl,
            })
          : new Map();

      return {
        workbench: normalizeWorkbench(payload, adviceReviewDetails),
        error: null,
      };
    } catch {
      return {
        workbench: null,
        error: "Event workbench is temporarily unavailable.",
      };
    }
  },
);

export async function getEventWorkbench({
  eventId,
  session,
  fetchImpl = fetch,
  baseUrl,
}: GetEventWorkbenchOptions): Promise<EventWorkbenchFeed> {
  return loadEventWorkbench(
    eventId,
    serializeSessionCacheKey(session),
    resolveApiBaseUrl(baseUrl),
    fetchImpl,
  );
}

export async function approveAdviceReview({
  adviceId,
  outputMode,
  session,
  fetchImpl = fetch,
  baseUrl,
}: ApproveAdviceReviewOptions): Promise<AdviceReviewActionResult> {
  const currentSession = await resolveServerSessionInput(session);
  if (!currentSession || !canReviewAdvice(currentSession) || !outputMode) {
    return {
      advice: null,
      error: REVIEW_ERROR_MESSAGE,
    };
  }

  try {
    const idempotencyKey = randomUUID();
    const response = await fetchImpl(new URL(`/api/v1/advice/${adviceId}/approve`, resolveApiBaseUrl(baseUrl)).toString(), {
      method: "POST",
      headers: {
        ...withSessionHeaders(currentSession, {
          Accept: "application/json",
        }),
        "Content-Type": "application/json",
        "Idempotency-Key": idempotencyKey,
      },
      body: JSON.stringify({
        output_mode: outputMode,
      }),
    });

    if (!response.ok) {
      return {
        advice: null,
        error: REVIEW_ERROR_MESSAGE,
      };
    }

    return {
      advice: normalizeReviewSnapshot((await response.json()) as AdviceReviewResponse),
      error: null,
    };
  } catch {
    return {
      advice: null,
      error: REVIEW_ERROR_MESSAGE,
    };
  }
}

export async function rejectAdviceReview({
  adviceId,
  reason,
  session,
  fetchImpl = fetch,
  baseUrl,
}: RejectAdviceReviewOptions): Promise<AdviceReviewActionResult> {
  const currentSession = await resolveServerSessionInput(session);
  const trimmedReason = reason.trim();

  if (!trimmedReason) {
    return {
      advice: null,
      error: "A rejection reason is required.",
    };
  }

  if (!currentSession || !canReviewAdvice(currentSession)) {
    return {
      advice: null,
      error: REVIEW_ERROR_MESSAGE,
    };
  }

  try {
    const idempotencyKey = randomUUID();
    const response = await fetchImpl(new URL(`/api/v1/advice/${adviceId}/reject`, resolveApiBaseUrl(baseUrl)).toString(), {
      method: "POST",
      headers: {
        ...withSessionHeaders(currentSession, {
          Accept: "application/json",
        }),
        "Content-Type": "application/json",
        "Idempotency-Key": idempotencyKey,
      },
      body: JSON.stringify({
        reason: trimmedReason,
      }),
    });

    if (!response.ok) {
      return {
        advice: null,
        error: REVIEW_ERROR_MESSAGE,
      };
    }

    return {
      advice: normalizeReviewSnapshot((await response.json()) as AdviceReviewResponse),
      error: null,
    };
  } catch {
    return {
      advice: null,
      error: REVIEW_ERROR_MESSAGE,
    };
  }
}
import { randomUUID } from "node:crypto";
