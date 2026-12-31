"use client";

import React, { useState, useTransition } from "react";

import { StatusBanner } from "@/components/shared/StatusBanner";
import type { AdviceReviewActionResult, AdviceReviewSnapshot } from "@/server/dal/workbench";

type AdviceApprovalPanelClientProps = {
  adviceId: string;
  reviewStatus: string;
  reviewedBy: string | null;
  reviewedAt: string | null;
  approveAction: () => Promise<AdviceReviewActionResult>;
  rejectAction: (reason: string) => Promise<AdviceReviewActionResult>;
};

function formatLabel(value: string) {
  return value.replaceAll("_", " ");
}

function formatReviewedAt(value: string | null) {
  if (!value) {
    return "Not reviewed yet";
  }

  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "UTC",
  }).format(parsed);
}

export default function AdviceApprovalPanelClient({
  adviceId,
  reviewStatus,
  reviewedBy,
  reviewedAt,
  approveAction,
  rejectAction,
}: AdviceApprovalPanelClientProps) {
  const [review, setReview] = useState<AdviceReviewSnapshot>({
    id: adviceId,
    reviewStatus,
    reviewedBy,
    reviewedAt,
  });
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState("");
  const [isPending, startTransition] = useTransition();

  const applyResult = (result: AdviceReviewActionResult) => {
    if (result.error) {
      setError(result.error);
      setStatusMessage("");
      return;
    }

    if (result.advice) {
      setReview(result.advice);
      const formattedStatus = formatLabel(result.advice.reviewStatus);
      const reviewerSuffix = result.advice.reviewedBy ? ` by ${result.advice.reviewedBy}` : "";
      setStatusMessage(`Review status updated to ${formattedStatus}${reviewerSuffix}.`);
    }

    setError(null);
  };

  const handleApprove = () => {
    startTransition(async () => {
      applyResult(await approveAction());
    });
  };

  const handleReject = () => {
    const trimmedReason = reason.trim();
    if (!trimmedReason) {
      setError("A rejection reason is required.");
      setStatusMessage("");
      return;
    }

    startTransition(async () => {
      const result = await rejectAction(trimmedReason);
      applyResult(result);
      if (!result.error) {
        setReason("");
      }
    });
  };

  const liveStatusMessage = isPending ? "Updating review status..." : statusMessage;

  return (
    <div className="advice-approval-panel" aria-busy={isPending}>
      <div>
        <p className="eyebrow">Current review status</p>
        <div className="event-card__badges">
          <span className="event-pill event-pill--ghost">{formatLabel(review.reviewStatus)}</span>
          {review.reviewedBy ? <span className="event-pill event-pill--ghost">Reviewed by {review.reviewedBy}</span> : null}
        </div>
        <p className="muted">Reviewed {formatReviewedAt(review.reviewedAt)}.</p>
      </div>

      <p className="sr-only" role="status" aria-live="polite" aria-atomic="true">
        {liveStatusMessage}
      </p>

      <div aria-live="assertive" aria-atomic="true">
        {error ? <StatusBanner variant="error">{error}</StatusBanner> : null}
      </div>

      <label className="event-create__field">
        <span>Reason</span>
        <textarea
          name="reason"
          placeholder="Required only when rejecting this advice."
          required
          rows={3}
          value={reason}
          onInput={(event) => {
            setReason(event.currentTarget.value);
            if (error) {
              setError(null);
            }
          }}
        />
      </label>

      <div className="advice-approval-panel__actions">
        <button className="primary-button" data-action="approve" disabled={isPending} onClick={handleApprove} type="button">
          Approve
        </button>
        <button className="secondary-button" data-action="reject" disabled={isPending} onClick={handleReject} type="button">
          Reject
        </button>
      </div>
    </div>
  );
}
