"use client";

import React, { useMemo, useState } from "react";

import { useSession } from "@/app/providers";
import { PermissionGate } from "@/components/shared/PermissionGate";
import { canReviewAdvice } from "@/server/auth/permissions";
import type { EventWorkbenchViewModel } from "@/server/dal/workbench";

type AdviceSummaryItem = EventWorkbenchViewModel["adviceSummary"][number];

type AdviceApprovalPanelClientProps = {
  advice: AdviceSummaryItem;
  eventId: string;
  versionId: string;
};

type AdviceListPayload = {
  items: Array<{
    id: string;
    output_mode: string;
  }>;
};

function resolveApiBaseUrl() {
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";
}

function formatReviewStatus(value: string) {
  return value.replaceAll("_", " ");
}

export function AdviceApprovalPanelClient({ advice, eventId, versionId }: AdviceApprovalPanelClientProps) {
  const session = useSession();
  const canReview = canReviewAdvice(session);
  const [reviewStatus, setReviewStatus] = useState(advice.reviewStatus);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const baseUrl = useMemo(() => resolveApiBaseUrl(), []);

  async function loadOutputMode() {
    const url = new URL(`/api/v1/events/${eventId}/advice`, baseUrl);
    url.searchParams.set("version_id", versionId);

    const response = await fetch(url.toString(), {
      headers: {
        Accept: "application/json",
      },
    });

    if (!response.ok) {
      throw new Error("Unable to load advice details.");
    }

    const payload = (await response.json()) as AdviceListPayload;
    const selectedAdvice = payload.items.find((item) => item.id === advice.id);
    if (!selectedAdvice) {
      throw new Error("Unable to locate the selected advice.");
    }
    return selectedAdvice.output_mode;
  }

  async function handleApprove() {
    setError(null);
    setIsSubmitting(true);

    try {
      const outputMode = await loadOutputMode();
      const response = await fetch(`${baseUrl}/api/v1/advice/${advice.id}/approve`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": crypto.randomUUID(),
        },
        body: JSON.stringify({ output_mode: outputMode }),
      });

      if (!response.ok) {
        throw new Error("Unable to approve this advice right now.");
      }

      setReviewStatus("approved");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to approve this advice right now.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleReject() {
    if (!reason.trim()) {
      setError("Enter a reason before rejecting this advice.");
      return;
    }

    setError(null);
    setIsSubmitting(true);

    try {
      const response = await fetch(`${baseUrl}/api/v1/advice/${advice.id}/reject`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Idempotency-Key": crypto.randomUUID(),
        },
        body: JSON.stringify({ reason: reason.trim() }),
      });

      if (!response.ok) {
        throw new Error("Unable to reject this advice right now.");
      }

      setReviewStatus("rejected");
      setReason("");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to reject this advice right now.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <PermissionGate allowed={canReview}>
      <div className="event-card__meta">
        <div>
          <dt>Review controls</dt>
          <dd>{formatReviewStatus(reviewStatus)}</dd>
        </div>
      </div>
      <div>
        <button data-action="approve" disabled={isSubmitting} onClick={() => void handleApprove()} type="button">
          Approve
        </button>
        <button data-action="reject" disabled={isSubmitting} onClick={() => void handleReject()} type="button">
          Reject
        </button>
      </div>
      <label>
        Reason
        <textarea onChange={(event) => setReason(event.target.value)} value={reason} />
      </label>
      {error ? <p className="event-home__alert">{error}</p> : null}
    </PermissionGate>
  );
}
