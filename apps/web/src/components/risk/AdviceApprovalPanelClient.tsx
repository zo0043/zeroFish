"use client";

import React, { useRef, useState, useTransition } from "react";

import { FormField } from "@/components/shared/FormField";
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
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();
  const reasonRef = useRef<HTMLTextAreaElement>(null);

  const applyResult = (result: AdviceReviewActionResult) => {
    if (result.error) {
      setReasonError(null);
      setActionError(result.error);
      return;
    }

    if (result.advice) {
      setReview(result.advice);
    }

    setReasonError(null);
    setActionError(null);
  };

  const handleApprove = () => {
    setReasonError(null);
    setActionError(null);
    startTransition(async () => {
      applyResult(await approveAction());
    });
  };

  const handleReject = () => {
    const trimmedReason = reason.trim();
    if (!trimmedReason) {
      setActionError(null);
      setReasonError("A rejection reason is required.");
      reasonRef.current?.focus();
      return;
    }

    setReasonError(null);
    setActionError(null);
    startTransition(async () => {
      const result = await rejectAction(trimmedReason);
      applyResult(result);
      if (!result.error) {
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

      {actionError ? (
        <p className="event-home__alert" role="alert">
          {actionError}
        </p>
      ) : null}

      <FormField
        error={reasonError}
        hint="Required only when rejecting this advice. Leave blank to approve."
        label="Reason"
      >
        <textarea
          name="reason"
          placeholder="Explain why this advice is being rejected."
          ref={reasonRef}
          rows={3}
          value={reason}
          onChange={(event) => {
            setReason(event.currentTarget.value);
            if (reasonError) {
              setReasonError(null);
            }
            if (actionError) {
              setActionError(null);
            }
          }}
          onInput={(event) => {
            setReason(event.currentTarget.value);
            if (reasonError) {
              setReasonError(null);
            }
            if (actionError) {
              setActionError(null);
            }
          }}
        />
      </FormField>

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
