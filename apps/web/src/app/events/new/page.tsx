import React from "react";

import { submitCreateEvent } from "./actions";
import { routes } from "@/lib/routes";

type NewEventPageProps = {
  searchParams: Promise<{ error?: string | string[] }> | { error?: string | string[] };
};

export default async function NewEventPage({ searchParams }: NewEventPageProps) {
  const resolvedSearchParams = await Promise.resolve(searchParams);
  const rawError = Array.isArray(resolvedSearchParams.error)
    ? resolvedSearchParams.error[0]
    : resolvedSearchParams.error;
  const errorMessage = typeof rawError === "string" && rawError.trim() ? rawError.trim() : null;
  const titleDescribedBy = errorMessage ? "event-title-hint event-create-error" : "event-title-hint";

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

        {errorMessage ? (
          <p className="event-home__alert" id="event-create-error" role="alert" tabIndex={-1}>
            {errorMessage}
          </p>
        ) : null}

        <form action={submitCreateEvent} className="event-create__form">
          <div className="event-create__field">
            <label htmlFor="event-title">Event title</label>
            <input
              aria-describedby={titleDescribedBy}
              aria-invalid={Boolean(errorMessage)}
              id="event-title"
              maxLength={300}
              minLength={3}
              name="title"
              placeholder="Central bank surprise guidance"
              required
            />
            <p className="muted event-create__hint" id="event-title-hint">
              Required. Enter 3 to 300 characters.
            </p>
          </div>

          <div className="event-create__field">
            <label htmlFor="event-kind">Kind</label>
            <select defaultValue="policy" id="event-kind" name="kind">
              <option value="policy">Policy</option>
              <option value="geopolitical">Geopolitical</option>
              <option value="composite">Composite</option>
            </select>
          </div>

          <div className="event-create__field">
            <label htmlFor="event-manual-hypothesis">Manual hypothesis</label>
            <textarea
              id="event-manual-hypothesis"
              name="manualHypothesis"
              placeholder="Summarize the first-order market or policy hypothesis for operators."
              rows={5}
            />
          </div>

          <button className="primary-button" type="submit">
            Launch event
          </button>
        </form>
      </section>
    </main>
  );
}
