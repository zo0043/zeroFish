import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { StatusBanner } from "./StatusBanner";

const currentDir = path.dirname(fileURLToPath(import.meta.url));

describe("StatusBanner", () => {
  it("renders error banners with role=alert, aria-live=assertive, aria-atomic=true, and event-home__alert class", () => {
    const markup = renderToStaticMarkup(
      <StatusBanner variant="error">Operation status is temporarily unavailable.</StatusBanner>,
    );

    const template = document.createElement("template");
    template.innerHTML = markup;
    const banner = template.content.querySelector("p");

    expect(banner).not.toBeNull();
    expect(banner?.className).toBe("event-home__alert");
    expect(banner?.getAttribute("role")).toBe("alert");
    expect(banner?.getAttribute("aria-live")).toBe("assertive");
    expect(banner?.getAttribute("aria-atomic")).toBe("true");
    expect(banner?.textContent).toBe("Operation status is temporarily unavailable.");
  });

  it("renders status banners with role=status, aria-live=polite, aria-atomic=true, and event-home__alert class", () => {
    const markup = renderToStaticMarkup(
      <StatusBanner variant="status">Experiment branch results are not ready yet.</StatusBanner>,
    );

    const template = document.createElement("template");
    template.innerHTML = markup;
    const banner = template.content.querySelector("p");

    expect(banner).not.toBeNull();
    expect(banner?.className).toBe("event-home__alert");
    expect(banner?.getAttribute("role")).toBe("status");
    expect(banner?.getAttribute("aria-live")).toBe("polite");
    expect(banner?.getAttribute("aria-atomic")).toBe("true");
    expect(banner?.textContent).toBe("Experiment branch results are not ready yet.");
  });

  it("merges an optional className with event-home__alert", () => {
    const markup = renderToStaticMarkup(
      <StatusBanner variant="status" className="custom-banner">
        Ready soon
      </StatusBanner>,
    );

    const template = document.createElement("template");
    template.innerHTML = markup;
    const banner = template.content.querySelector("p");

    expect(banner?.className).toBe("event-home__alert custom-banner");
  });

  it("does not include a use client directive so Server Components can render it directly", () => {
    const source = fs.readFileSync(path.join(currentDir, "StatusBanner.tsx"), "utf8");
    expect(source).not.toMatch(/["']use client["']/);
  });
});
