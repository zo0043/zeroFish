import React from "react";

import { routes } from "@/lib/routes";
import { getEventAudit } from "@/server/dal/audit";

type EventAuditPageProps = {
  params: Promise<{ eventId: string }> | { eventId: string };
};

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

export default async function EventAuditPage({ params }: EventAuditPageProps) {
  const { eventId } = await Promise.resolve(params);
  const feed = await getEventAudit({ eventId });

  if (!feed.audit) {
    return (
      <main className="page-shell page-shell--home">
        <section className="event-detail">
          <div className="event-detail__hero">
            <p className="eyebrow">Event audit</p>
            <h1>Audit unavailable</h1>
            <p className="event-home__alert">{feed.error ?? "Event audit is temporarily unavailable."}</p>
            <a className="detail-link" href={routes.events.detail(eventId)}>
              Return to dashboard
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
          <a className="detail-link detail-link--muted" href={routes.events.detail(eventId)}>
            Back to dashboard
          </a>
          <h1>Audit timeline</h1>
          <p className="muted">
            Server-rendered activity log for this event. Entries are ordered from newest to oldest
            using the current backend audit feed.
          </p>
        </div>

        <section className="event-detail__panel">
          <p className="eyebrow">Timeline</p>
          <h2>Audit timeline</h2>
          {audit.items.length > 0 ? (
            <div className="event-evidence-list">
              {audit.items.map((item) => (
                <article className="event-evidence-item" key={item.id}>
                  <div className="event-card__badges">
                    <span className="event-pill">{formatLabel(item.actorType)}</span>
                    {item.targetType ? (
                      <span className="event-pill event-pill--ghost">{formatLabel(item.targetType)}</span>
                    ) : null}
                  </div>
                  <h3>{item.action}</h3>
                  <p className="muted">
                    {item.actorId ? `Actor ${item.actorId}. ` : ""}
                    {item.targetId ? `Target ${item.targetId}. ` : ""}
                    Recorded {formatUpdatedAt(item.createdAt)}.
                  </p>
                  {item.metadata.length > 0 ? (
                    <dl className="event-card__meta">
                      {item.metadata.map((detail) => (
                        <div key={`${item.id}-${detail.key}`}>
                          <dt>{formatLabel(detail.key)}</dt>
                          <dd>{detail.value}</dd>
                        </div>
                      ))}
                    </dl>
                  ) : null}
                </article>
              ))}
            </div>
          ) : (
            <p className="muted">No audit entries have been recorded for this event yet.</p>
          )}
          {audit.page.hasMore ? (
            <p className="muted">Additional audit records are available from the backend cursor.</p>
          ) : null}
        </section>
      </section>
    </main>
  );
}
