"use client";

import React, { useId, useRef, useState, useTransition } from "react";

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
  const [isPending, startTransition] = useTransition();
  const fieldId = useId();
  const reasonRef = useRef<HTMLTextAreaElement>(null);
  const reasonId = `${fieldId}-reason`;
  const hintId = `${fieldId}-reason-hint`;
  const errorId = `${fieldId}-reason-error`;
  const describedBy = error ? `${hintId} ${errorId}` : hintId;

  const applyResult = (result: AdviceReviewActionResult) => {
    if (result.error) {
      setError(result.error);
      return;
    }

    if (result.advice) {
      setReview(result.advice);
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
      reasonRef.current?.focus();
      return;
    }

    startTransition(async () => {
      const result = await rejectAction(trimmedReason);
      applyResult(result);
      if (result.error) {
        reasonRef.current?.focus();
      } else {
        setReason("");
      }
    });
  };

  return (
    <div className="advice-approval-panel">
      <div>
        <p className="eyebrow">Current review status</p>
        <div className="event-card__badges">
          <span className="event-pill event-pill--ghost">{formatLabel(review.reviewStatus)}</span>
          {review.reviewedBy ? <span className="event-pill event-pill--ghost">Reviewed by {review.reviewedBy}</span> : null}
        </div>
        <p className="muted">Reviewed {formatReviewedAt(review.reviewedAt)}.</p>
      </div>

      {error ? (
        <p className="event-home__alert" id={errorId} role="alert">
          {error}
        </p>
      ) : null}

      <div className="event-create__field">
        <label htmlFor={reasonId}>Reason</label>
        <textarea
          ref={reasonRef}
          aria-describedby={describedBy}
          aria-invalid={Boolean(error)}
          id={reasonId}
          name="reason"
          rows={3}
          value={reason}
          onInput={(event) => {
            setReason(event.currentTarget.value);
            if (error) {
              setError(null);
            }
          }}
        />
        <p className="muted event-create__hint" id={hintId}>
          Required only when rejecting this advice.
        </p>
      </div>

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
