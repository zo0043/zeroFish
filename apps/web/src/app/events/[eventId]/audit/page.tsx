import type { Metadata } from "next";
import React from "react";

import UnauthorizedView from "@/app/unauthorized";
import { ACCESS_DENIED_TITLE, formatPageTitle } from "@/lib/page-title";
import { routes } from "@/lib/routes";
import { resolveServerSession } from "@/server/auth/__init__";
import { canViewAudit } from "@/server/auth/permissions";
import { getEventAudit } from "@/server/dal/audit";

type EventAuditPageProps = {
  params: Promise<{ eventId: string }> | { eventId: string };
};

export async function generateMetadata({ params }: EventAuditPageProps): Promise<Metadata> {
  const { eventId } = await Promise.resolve(params);
  const session = await resolveServerSession();

  if (!session || !canViewAudit(session)) {
    return {
      title: ACCESS_DENIED_TITLE,
    };
  }

  return {
    title: formatPageTitle({
      entity: eventId,
      context: "Event audit trail",
      fallback: "Event audit trail",
    }),
  };
}

function formatLabel(value: string) {
  return value.replaceAll("_", " ").replaceAll(".", " ");
}

function formatTimestamp(value: string) {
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

export default async function EventAuditPage({ params }: EventAuditPageProps) {
  const { eventId } = await Promise.resolve(params);
  const session = await resolveServerSession();

  if (!session || !canViewAudit(session)) {
    return <UnauthorizedView />;
  }

  const feed = await getEventAudit({ eventId, session });

  if (!feed.audit) {
    return (
      <main className="page-shell page-shell--home">
        <section className="event-detail">
          <div className="event-detail__hero">
            <p className="eyebrow">Event audit</p>
            <h1>Audit unavailable</h1>
            <p className="event-home__alert">{feed.error ?? "Event audit is temporarily unavailable."}</p>
            <a className="detail-link" href={routes.eventWorkbench(eventId)}>
              Return to workbench
            </a>
          </div>
        </section>
      </main>
    );
  }

  const { audit } = feed;

  return (
    <main className="page-shell page-shell--home">
      <section className="event-detail">
        <div className="event-detail__hero">
          <p className="eyebrow">Event audit</p>
          <a className="detail-link detail-link--muted" href={routes.eventWorkbench(eventId)}>
            Back to workbench
          </a>
          <h1>Audit trail</h1>
          <p className="muted">
            {audit.entries.length} recorded actions for this event. Use this page to review version references,
            governance decisions, and actor context.
          </p>
        </div>

        <section className="event-detail__grid">
          <article className="event-detail__panel">
            <p className="eyebrow">Versions</p>
            <h2>Version references</h2>
            {audit.versionReferences.length > 0 ? (
              <div className="event-evidence-list">
                {audit.versionReferences.map((reference) => (
                  <article className="event-evidence-item" key={`${reference.key}-${reference.value}`}>
                    <h3>{formatLabel(reference.key)}</h3>
                    <p className="muted">{reference.value}</p>
                  </article>
                ))}
              </div>
            ) : (
              <p className="muted">No version references have been captured in the current audit window.</p>
            )}
          </article>

          <article className="event-detail__panel">
            <p className="eyebrow">Pagination</p>
            <h2>Feed status</h2>
            <dl className="event-card__meta">
              <div>
                <dt>Total records</dt>
                <dd>{audit.entries.length}</dd>
              </div>
              <div>
                <dt>Has more</dt>
                <dd>{audit.hasMore ? "Yes" : "No"}</dd>
              </div>
              <div>
                <dt>Next cursor</dt>
                <dd>{audit.nextCursor ?? "None"}</dd>
              </div>
              <div>
                <dt>Event ID</dt>
                <dd>{audit.eventId}</dd>
              </div>
            </dl>
          </article>
        </section>

        <section className="event-detail__panel">
          <p className="eyebrow">Actions</p>
          <h2>Action log</h2>
          {audit.entries.length > 0 ? (
            <div className="event-evidence-list">
              {audit.entries.map((entry) => (
                <article className="event-evidence-item" key={entry.id}>
                  <div className="event-card__badges">
                    <span className="event-pill event-pill--ghost">{formatLabel(entry.action)}</span>
                    <span className="event-pill event-pill--ghost">{formatLabel(entry.actorType)}</span>
                    {entry.targetType ? <span className="event-pill event-pill--ghost">{formatLabel(entry.targetType)}</span> : null}
                  </div>
                  <h3>{entry.reason ?? "No explicit reason captured"}</h3>
                  <p className="muted">{formatTimestamp(entry.createdAt)}</p>
                  <dl className="event-card__meta">
                    <div>
                      <dt>Actor</dt>
                      <dd>{entry.actorId ?? "Unknown actor"}</dd>
                    </div>
                    <div>
                      <dt>Target</dt>
                      <dd>{entry.targetId ?? "No target id"}</dd>
                    </div>
                    <div>
                      <dt>Correlation</dt>
                      <dd>{entry.correlationId ?? "Unavailable"}</dd>
                    </div>
                    <div>
                      <dt>Operation</dt>
                      <dd>{entry.operationId ?? "Unavailable"}</dd>
                    </div>
                  </dl>
                </article>
              ))}
            </div>
          ) : (
            <p className="muted">No audit records are available for this event yet.</p>
          )}
        </section>
      </section>
    </main>
  );
}
