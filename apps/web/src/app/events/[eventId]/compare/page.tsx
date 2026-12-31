import type { Metadata } from "next";
import React from "react";

import UnauthorizedView from "@/app/unauthorized";
import AdviceApprovalPanelClient from "@/components/risk/AdviceApprovalPanelClient";
import { ACCESS_DENIED_TITLE, formatPageTitle } from "@/lib/page-title";
import { routes } from "@/lib/routes";
import { resolveServerSession } from "@/server/auth/__init__";
import { getEventExperimentCompare } from "@/server/dal/compare";
import { approveAdviceReview, rejectAdviceReview, type AdviceReviewActionResult } from "@/server/dal/workbench";

function formatLabel(value: string) {
  return value.replaceAll("_", " ");
}

type Props = {
  params: Promise<{ eventId: string }> | { eventId: string };
  searchParams: Promise<{ branchId?: string; versionId?: string }> | { branchId?: string; versionId?: string };
};

export async function generateMetadata({ params, searchParams }: Props): Promise<Metadata> {
  const { eventId } = await Promise.resolve(params);
  const resolvedSearchParams = await Promise.resolve(searchParams);
  const session = await resolveServerSession();

  if (!session) {
    return {
      title: ACCESS_DENIED_TITLE,
    };
  }

  if (!resolvedSearchParams.branchId || !resolvedSearchParams.versionId) {
    return {
      title: formatPageTitle({
        fallback: "Experiment comparison",
      }),
    };
  }

  const feed = await getEventExperimentCompare({
    eventId,
    branchId: resolvedSearchParams.branchId,
    versionId: resolvedSearchParams.versionId,
    session,
  });

  return {
    title: formatPageTitle({
      entity: feed.compare?.experimentBranch.name,
      context: "Experiment comparison",
      fallback: "Experiment comparison",
    }),
  };
}

async function approveAdviceReviewAction(adviceId: string): Promise<AdviceReviewActionResult> {
  "use server";
  return approveAdviceReview({ adviceId, outputMode: "research" });
}

async function rejectAdviceReviewAction(adviceId: string, reason: string): Promise<AdviceReviewActionResult> {
  "use server";
  return rejectAdviceReview({ adviceId, reason });
}

export default async function EventExperimentComparePage({ params, searchParams }: Props) {
  const { eventId } = await Promise.resolve(params);
  const resolvedSearchParams = await Promise.resolve(searchParams);
  const session = await resolveServerSession();

  if (!session) {
    return <UnauthorizedView />;
  }

  if (!resolvedSearchParams.branchId || !resolvedSearchParams.versionId) {
    return (
      <main className="page-shell page-shell--home">
        <section className="event-detail">
          <div className="event-detail__hero">
            <p className="eyebrow">Experiment comparison</p>
            <h1>Comparison unavailable</h1>
            <p className="event-home__alert">An experiment branch and version are required to compare results.</p>
            <a className="detail-link" href={routes.eventWorkbench(eventId)}>Return to workbench</a>
          </div>
        </section>
      </main>
    );
  }

  const feed = await getEventExperimentCompare({
    eventId,
    branchId: resolvedSearchParams.branchId,
    versionId: resolvedSearchParams.versionId,
    session,
  });

  if (!feed.compare) {
    return (
      <main className="page-shell page-shell--home">
        <section className="event-detail">
          <div className="event-detail__hero">
            <p className="eyebrow">Experiment comparison</p>
            <h1>Comparison unavailable</h1>
            <p className="event-home__alert">{feed.error ?? "Experiment comparison is temporarily unavailable."}</p>
            <a className="detail-link" href={routes.eventWorkbench(eventId)}>Return to workbench</a>
          </div>
        </section>
      </main>
    );
  }

  const { compare } = feed;

  return (
    <main className="page-shell page-shell--home">
      <section className="event-detail">
        <div className="event-detail__hero">
          <p className="eyebrow">Experiment comparison</p>
          <a className="detail-link detail-link--muted" href={routes.eventWorkbench(eventId)}>Back to workbench</a>
          <h1>{compare.experimentBranch.name}</h1>
          <p className="muted">Comparing version {compare.versionId} against baseline {compare.baselineBranch.name}.</p>
        </div>

        {!compare.status.compareReady ? (
          <section className="event-detail__panel">
            <p className="eyebrow">Status</p>
            <h2>Comparison not ready</h2>
            <p className="event-home__alert">{compare.status.message ?? "Experiment branch results are not ready yet."}</p>
          </section>
        ) : null}

        {compare.status.compareReady ? (
          <section className="event-detail__panel">
            <p className="eyebrow">Delta summary</p>
            <div>
              {compare.summary.map((item) => (
                <p key={item}>{item}</p>
              ))}
            </div>
          </section>
        ) : null}

        <section className="event-detail__grid">
          <article className="event-detail__panel">
            <p className="eyebrow">Baseline</p>
            <h2>{compare.baselineBranch.name}</h2>
          </article>
          <article className="event-detail__panel">
            <p className="eyebrow">Experiment</p>
            <h2>{compare.experimentBranch.name}</h2>
          </article>
        </section>

        <section className="event-detail__grid">
          <article className="event-detail__panel">
            <p className="eyebrow">Group reactions</p>
            <div>{compare.baseline.groupMatrix.map((row) => <p key={`baseline-${row.groupCode}`}>{row.groupCode}: {row.T1D ?? "None"}</p>)}</div>
          </article>
          <article className="event-detail__panel">
            <p className="eyebrow">Group reactions</p>
            <div>{compare.experiment.groupMatrix.map((row) => <p key={`experiment-${row.groupCode}`}>{row.groupCode}: {row.T1D ?? "None"}</p>)}</div>
          </article>
        </section>

        <section className="event-detail__grid">
          <article className="event-detail__panel">
            <p className="eyebrow">Pricing</p>
            <h2>{compare.baseline.pricingState ? formatLabel(compare.baseline.pricingState.state) : "Unavailable"}</h2>
          </article>
          <article className="event-detail__panel">
            <p className="eyebrow">Pricing</p>
            <h2>{compare.experiment.pricingState ? formatLabel(compare.experiment.pricingState.state) : "Unavailable"}</h2>
          </article>
        </section>

        <section className="event-detail__grid">
          <article className="event-detail__panel">
            <p className="eyebrow">Market impacts</p>
            <div>{compare.baseline.marketImpacts.map((item) => <p key={`baseline-${item.assetKey}-${item.horizon}`}>{item.assetKey}</p>)}</div>
          </article>
          <article className="event-detail__panel">
            <p className="eyebrow">Market impacts</p>
            <div>{compare.experiment.marketImpacts.map((item) => <p key={`experiment-${item.assetKey}-${item.horizon}`}>{item.assetKey}</p>)}</div>
          </article>
        </section>

        {compare.experiment.advice.length > 0 ? (
          <section className="event-detail__panel">
            <p className="eyebrow">Experiment advice</p>
            <div className="event-create__form">
              {compare.experiment.advice.map((advice) => (
                <article key={advice.id} className="event-card">
                  <p className="eyebrow">{formatLabel(advice.outputMode)}</p>
                  <h2>{advice.title}</h2>
                  <AdviceApprovalPanelClient
                    adviceId={advice.id}
                    reviewStatus={advice.reviewStatus}
                    reviewedBy={advice.reviewedBy}
                    reviewedAt={advice.reviewedAt}
                    approveAction={approveAdviceReviewAction.bind(null, advice.id)}
                    rejectAction={rejectAdviceReviewAction.bind(null, advice.id)}
                  />
                </article>
              ))}
            </div>
          </section>
        ) : null}
      </section>
    </main>
  );
}
