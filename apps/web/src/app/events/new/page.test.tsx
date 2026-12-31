import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import NewEventPage, { metadata } from "./page";

describe("NewEventPage", () => {
  it("exports static page metadata", () => {
    expect(metadata.title).toBe("Create live event");
  });
  it("renders the MVP create-event form", async () => {
    const markup = renderToStaticMarkup(await NewEventPage({ searchParams: Promise.resolve({}) }));

    expect(markup).toContain("Create live event");
    expect(markup).toContain('name="title"');
    expect(markup).toContain('name="kind"');
    expect(markup).toContain('name="manualHypothesis"');
    expect(markup).toContain("Launch event");
  });

  it("renders an inline error when redirected back with a failure reason", async () => {
    const markup = renderToStaticMarkup(
      await NewEventPage({
        searchParams: Promise.resolve({ error: "Unable to create the event right now." }),
      }),
    );

    expect(markup).toContain("Unable to create the event right now.");
    expect(markup).toContain("Back to live events");
  });
});
