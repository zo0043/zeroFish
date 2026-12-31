import type { Metadata } from "next";
import React from "react";

import { routes } from "@/lib/routes";
import { listHomeEvents } from "@/server/dal/events";

// Next.js App Router applies root layout's title.template only to child segments, not app/page.tsx.
export const metadata: Metadata = {
  title: "Live event workbench | zeroFish",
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

export default async function HomePage() {
  const feed = await listHomeEvents();

  return (
    <main className="page-shell page-shell--home">
      <section className="event-home">
        <div className="event-home__hero">
          <p className="eyebrow">zeroFish MVP</p>
          <h1>Live event workbench</h1>
          <p className="muted">
            Monitor policy and geopolitical events with a single live feed sourced from the API.
            This is the first operator-facing slice of the MVP.
          </p>
          <a className="detail-link" href={routes.eventCreate()}>
            Create event
          </a>
        </div>

        {feed.error ? <p className="event-home__alert">{feed.error}</p> : null}

        {feed.items.length > 0 ? (
          <section className="event-grid" aria-label="Live events">
            {feed.items.map((item) => (
              <article className="event-card" key={item.id}>
                <div className="event-card__badges">
                  <span className="event-pill">{formatLabel(item.status)}</span>
                  <span className="event-pill event-pill--ghost">{formatLabel(item.kind)}</span>
                  <span className="event-pill event-pill--ghost">{formatLabel(item.severity)}</span>
                </div>
                <h2>{item.title}</h2>
                <dl className="event-card__meta">
                  <div>
                    <dt>Region</dt>
                    <dd>{item.primaryRegion ?? "Unassigned"}</dd>
                  </div>
                  <div>
                    <dt>Asset focus</dt>
                    <dd>{item.primaryAssetClass ?? "Cross-asset"}</dd>
                  </div>
                  <div>
                    <dt>Uncertainty</dt>
                    <dd>{formatLabel(item.uncertaintyLevel)}</dd>
                  </div>
                  <div>
                    <dt>Updated</dt>
                    <dd>{formatUpdatedAt(item.updatedAt)}</dd>
                  </div>
                </dl>
                <a className="detail-link" href={routes.eventDashboard(item.id)}>
                  Open dashboard
                </a>
              </article>
            ))}
          </section>
        ) : (
          <section className="event-empty">
            <p className="eyebrow">Queue</p>
            <h2>No live events in the MVP feed yet</h2>
            <p className="muted">
              Start the API service or create an event to populate the homepage with live workbench
              entries.
            </p>
          </section>
        )}

        <section className="event-home__footer">
          <div>
            <p className="eyebrow">Feed size</p>
            <strong>{feed.items.length} tracked events</strong>
          </div>
          <p className="muted">Homepage reads `GET /api/v1/events` with a server-side no-store fetch.</p>
        </section>
      </section>
    </main>
  );
}
