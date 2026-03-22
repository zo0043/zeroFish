import React from "react";

import UnauthorizedView from "@/app/unauthorized";
import { routes } from "@/lib/routes";
import { resolveServerSession } from "@/server/auth/__init__";
import { getEventExperimentCompare } from "@/server/dal/compare";

function formatLabel(value: string) {
  return value.replaceAll("_", " ");
}

type Props = {
  params: Promise<{ eventId: string }> | { eventId: string };
  searchParams: Promise<{ branchId?: string; versionId?: string }> | { branchId?: string; versionId?: string };
};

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
      </section>
    </main>
  );
}
