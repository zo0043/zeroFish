import React from "react";

import { submitCreateEvent } from "./actions";
import { FormField } from "@/components/shared/FormField";
import { routes } from "@/lib/routes";

type NewEventPageProps = {
  searchParams: Promise<{ error?: string }> | { error?: string };
};

export default async function NewEventPage({ searchParams }: NewEventPageProps) {
  const resolvedSearchParams = await Promise.resolve(searchParams);
  const formError = resolvedSearchParams.error?.trim() || null;
  const formErrorId = formError ? "new-event-form-error" : undefined;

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

        {formError ? (
          <p className="event-home__alert" id={formErrorId} role="alert">
            {formError}
          </p>
        ) : null}

        <form action={submitCreateEvent} aria-describedby={formErrorId} className="event-create__form">
          <FormField
            describedBy={formErrorId}
            hint="Required. Must be between 3 and 300 characters."
            invalid={Boolean(formError)}
            label="Title"
          >
            <input
              maxLength={300}
              minLength={3}
              name="title"
              placeholder="Central bank surprise guidance"
              required
            />
          </FormField>

          <FormField hint="Select the category that best describes this event." label="Kind">
            <select defaultValue="policy" name="kind">
              <option value="policy">Policy</option>
              <option value="geopolitical">Geopolitical</option>
              <option value="composite">Composite</option>
            </select>
          </FormField>

          <FormField
            hint="Optional. Summarize the first-order market or policy hypothesis for operators."
            label="Manual hypothesis"
          >
            <textarea
              name="manualHypothesis"
              placeholder="Summarize the first-order market or policy hypothesis for operators."
              rows={5}
            />
          </FormField>

          <button className="primary-button" type="submit">
            Launch event
          </button>
        </form>
      </section>
    </main>
  );
}
