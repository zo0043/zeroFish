import type { Metadata } from "next";
import React from "react";

import { submitCreateEvent } from "./actions";
import { routes } from "@/lib/routes";

export const metadata: Metadata = {
  title: "Create live event",
};

type NewEventPageProps = {
  searchParams: Promise<{ error?: string }> | { error?: string };
};

export default async function NewEventPage({ searchParams }: NewEventPageProps) {
  const resolvedSearchParams = await Promise.resolve(searchParams);

  return (
    <main className="page-shell page-shell--home">
      <section className="event-create">
        <div className="event-create__hero">
          <p className="eyebrow">zeroFish MVP</p>
          <a className="detail-link detail-link--muted" href={routes.eventsHome()}>
            Back to live events
          </a>
          <h1>Create live event</h1>
          <p className="muted">
            Launch a new event from the MVP UI and jump straight into the dashboard once the API
            accepts it.
          </p>
        </div>

        {resolvedSearchParams.error ? <p className="event-home__alert">{resolvedSearchParams.error}</p> : null}

        <form action={submitCreateEvent} className="event-create__form">
          <label className="event-create__field">
            <span>Title</span>
            <input name="title" minLength={3} maxLength={300} placeholder="Central bank surprise guidance" required />
          </label>

          <label className="event-create__field">
            <span>Kind</span>
            <select defaultValue="policy" name="kind">
              <option value="policy">Policy</option>
              <option value="geopolitical">Geopolitical</option>
              <option value="composite">Composite</option>
            </select>
          </label>

          <label className="event-create__field">
            <span>Manual hypothesis</span>
            <textarea
              name="manualHypothesis"
              placeholder="Summarize the first-order market or policy hypothesis for operators."
              rows={5}
            />
          </label>

          <button className="primary-button" type="submit">
            Launch event
          </button>
        </form>
      </section>
    </main>
  );
}
