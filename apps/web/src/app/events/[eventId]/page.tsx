import type { Metadata } from "next";
import React from "react";

import { ACCESS_DENIED_TITLE, formatPageTitle } from "@/lib/page-title";
import { routes } from "@/lib/routes";
import { resolveServerSession } from "@/server/auth/__init__";
import { canViewAudit } from "@/server/auth/permissions";
import UnauthorizedView from "@/app/unauthorized";
import { getEventDashboard } from "@/server/dal/dashboard";

type EventDashboardPageProps = {
  params: Promise<{ eventId: string }> | { eventId: string };
};

export async function generateMetadata({ params }: EventDashboardPageProps): Promise<Metadata> {
  const { eventId } = await Promise.resolve(params);
  const session = await resolveServerSession();

  if (!session) {
    return {
      title: ACCESS_DENIED_TITLE,
    };
  }

  const feed = await getEventDashboard({ eventId, session });
  const entityTitle = feed.dashboard?.event.title ?? feed.bootstrap?.title;

  return {
    title: formatPageTitle({
      entity: entityTitle,
      fallback: "Event dashboard",
    }),
  };
}

function formatLabel(value: string) {
  return value.replaceAll("_", " ");
}

function formatUpdatedAt(value: string) {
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

function formatPercent(value: number | null) {
  if (value === null) {
    return "Unavailable";
  }

  return `${Math.round(value * 100)}%`;
}

export default async function EventDashboardPage({ params }: EventDashboardPageProps) {
  const { eventId } = await Promise.resolve(params);
  const session = await resolveServerSession();

  if (!session) {
    return <UnauthorizedView />;
  }

  const viewAuditEnabled = canViewAudit(session);

  const feed = await getEventDashboard({ eventId, session });

  if (feed.bootstrap) {
    const event = feed.bootstrap;

    return (
      <main className="page-shell page-shell--home">
        <section className="event-detail">
          <div className="event-detail__hero">
            <p className="eyebrow">Event dashboard</p>
            <a className="detail-link detail-link--muted" href={routes.eventsHome()}>
              Back to live events
            </a>
            <h1>{event.title}</h1>
            <div className="event-card__badges">
              <span className="event-pill">{formatLabel(event.status)}</span>
              <span className="event-pill event-pill--ghost">{formatLabel(event.kind)}</span>
              <span className="event-pill event-pill--ghost">{formatLabel(event.severity)}</span>
            </div>
            <p className="muted">
              Dashboard projection is still being prepared. You can already inspect the core event
              metadata while background analysis catches up.
            </p>
          </div>

          <section className="event-detail__grid">
            <article className="event-detail__panel">
              <p className="eyebrow">Bootstrap</p>
              <h2>Analysis is bootstrapping</h2>
              <dl className="event-card__meta">
                <div>
                  <dt>Region</dt>
                  <dd>{event.primaryRegion ?? "Unassigned"}</dd>
                </div>
                <div>
                  <dt>Asset focus</dt>
                  <dd>{event.primaryAssetClass ?? "Cross-asset"}</dd>
                </div>
                <div>
                  <dt>Uncertainty</dt>
                  <dd>{formatLabel(event.uncertaintyLevel)}</dd>
                </div>
                <div>
                  <dt>Updated</dt>
                  <dd>{formatUpdatedAt(event.updatedAt)}</dd>
                </div>
              </dl>
            </article>

            <article className="event-detail__panel">
              <p className="eyebrow">Readiness</p>
              <h2>No projection snapshot yet</h2>
              <p className="muted">
                Use the operation status page to monitor workflow progress, then return here for the
                full dashboard and workbench views.
              </p>
              <a className="detail-link" href={routes.eventWorkbench(event.id)}>
                Open workbench
              </a>
              {viewAuditEnabled ? (
                <a className="detail-link" href={routes.eventAudit(event.id)}>
                  Open audit trail
                </a>
              ) : null}
            </article>
          </section>
        </section>
      </main>
    );
  }

  if (!feed.dashboard) {
    return (
      <main className="page-shell page-shell--home">
        <section className="event-detail">
          <div className="event-detail__hero">
            <p className="eyebrow">Event dashboard</p>
            <h1>Dashboard unavailable</h1>
            <p className="event-home__alert">{feed.error ?? "Event dashboard is temporarily unavailable."}</p>
            <a className="detail-link" href={routes.eventsHome()}>
              Return to live events
            </a>
          </div>
        </section>
      </main>
    );
  }

  const { dashboard } = feed;

  return (
    <main className="page-shell page-shell--home">
      <section className="event-detail">
        <div className="event-detail__hero">
          <p className="eyebrow">Event dashboard</p>
          <a className="detail-link detail-link--muted" href={routes.eventsHome()}>
            Back to live events
          </a>
          <h1>{dashboard.event.title}</h1>
          <div className="event-card__badges">
            <span className="event-pill">{formatLabel(dashboard.event.status)}</span>
            <span className="event-pill event-pill--ghost">{formatLabel(dashboard.event.kind)}</span>
            <span className="event-pill event-pill--ghost">{formatLabel(dashboard.event.severity)}</span>
          </div>
          <p className="muted">
            Updated {formatUpdatedAt(dashboard.event.updatedAt)}. Region{" "}
            {dashboard.event.primaryRegion ?? "unassigned"}, asset focus{" "}
            {dashboard.event.primaryAssetClass ?? "cross-asset"}.
          </p>
          <a className="detail-link" href={routes.eventWorkbench(dashboard.event.id)}>
            Open workbench
          </a>
          {viewAuditEnabled ? (
            <a className="detail-link" href={routes.eventAudit(dashboard.event.id)}>
              Open audit trail
            </a>
          ) : null}
        </div>

        <section className="event-detail__grid">
          <article className="event-detail__panel">
            <p className="eyebrow">Baseline</p>
            <h2>Macro snapshot</h2>
            <dl className="event-card__meta">
              <div>
                <dt>Regime</dt>
                <dd>{dashboard.baseline.macroRegime ? formatLabel(dashboard.baseline.macroRegime) : "Unknown"}</dd>
              </div>
              <div>
                <dt>Pricing hint</dt>
                <dd>
                  {dashboard.baseline.pricingStateHint
                    ? formatLabel(dashboard.baseline.pricingStateHint)
                    : "Unknown"}
                </dd>
              </div>
              <div>
                <dt>Expectation gap</dt>
                <dd>{dashboard.baseline.expectationGap ?? "Unavailable"}</dd>
              </div>
              <div>
                <dt>Crowding</dt>
                <dd>{dashboard.baseline.crowdingScore ?? "Unavailable"}</dd>
              </div>
              <div>
                <dt>Liquidity</dt>
                <dd>{dashboard.baseline.liquidityScore ?? "Unavailable"}</dd>
              </div>
              <div>
                <dt>Uncertainty</dt>
                <dd>{formatLabel(dashboard.event.uncertaintyLevel)}</dd>
              </div>
            </dl>
          </article>

          <article className="event-detail__panel">
            <p className="eyebrow">Primary branch</p>
            <h2>{dashboard.primaryBranch.name ?? "No primary branch yet"}</h2>
            <p className="muted">
              Probability {formatPercent(dashboard.primaryBranch.probability)}. This page reads the latest
              dashboard projection only.
            </p>
            {dashboard.lastChangeSummary ? (
              <div className="event-detail__summary">
                <p className="eyebrow">Latest change</p>
                <p>{dashboard.lastChangeSummary}</p>
              </div>
            ) : null}
          </article>
        </section>

        <section className="event-detail__panel">
          <p className="eyebrow">Top evidence</p>
          <h2>Evidence driving the projection</h2>
          {dashboard.topEvidence.length > 0 ? (
            <div className="event-evidence-list">
              {dashboard.topEvidence.map((item) => (
                <article className="event-evidence-item" key={item.id}>
                  <div className="event-card__badges">
                    <span className="event-pill event-pill--ghost">{formatLabel(item.sourceType)}</span>
                    <span className="event-pill event-pill--ghost">
                      Credibility {Math.round(item.credibilityScore * 100)}%
                    </span>
                  </div>
                  <h3>{item.title ?? "Untitled evidence"}</h3>
                  <p className="muted">
                    {item.publishedAt ? `Published ${formatUpdatedAt(item.publishedAt)}` : "Publication time unavailable"}
                  </p>
                </article>
              ))}
            </div>
          ) : (
            <p className="muted">No evidence summaries are available in the current dashboard projection.</p>
          )}
        </section>
      </section>
    </main>
  );
}
