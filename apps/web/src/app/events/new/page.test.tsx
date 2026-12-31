import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import NewEventPage from "./page";

describe("NewEventPage", () => {
  it("renders the MVP create-event form with visible title instructions", async () => {
    const markup = renderToStaticMarkup(await NewEventPage({ searchParams: Promise.resolve({}) }));

    expect(markup).toContain("Create live event");
    expect(markup).toContain("Event title");
    expect(markup).toContain("Required. Enter 3 to 300 characters.");
    expect(markup).toContain('id="event-title"');
    expect(markup).toContain('aria-describedby="event-title-hint"');
    expect(markup).toContain('aria-invalid="false"');
    expect(markup).toContain('name="title"');
    expect(markup).toContain('name="kind"');
    expect(markup).toContain('name="manualHypothesis"');
    expect(markup).toContain("Launch event");
  });

  it("renders an inline alert linked to title when redirected back with a failure reason", async () => {
    const markup = renderToStaticMarkup(
      await NewEventPage({
        searchParams: Promise.resolve({ error: "Unable to create the event right now." }),
      }),
    );

    expect(markup).toContain('id="event-create-error" role="alert" tabindex="-1"');
    expect(markup).toContain("Unable to create the event right now.");
    expect(markup).toContain('aria-describedby="event-title-hint event-create-error"');
    expect(markup).toContain('aria-invalid="true"');
    expect(markup).toContain("Back to live events");
  });
});
