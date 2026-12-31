import React, { act, createRef } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { FormField } from "./FormField";

describe("FormField", () => {
  let container: HTMLDivElement;
  let root: Root;

  beforeEach(() => {
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(async () => {
    await act(async () => {
      root.unmount();
    });
    container.remove();
  });

  it("associates the label htmlFor with the generated control id and links hint text via aria-describedby", async () => {
    await act(async () => {
      root.render(
        <FormField hint="Must be between 3 and 300 characters." label="Title">
          <input name="title" type="text" />
        </FormField>,
      );
    });

    const label = container.querySelector("label");
    const input = container.querySelector("input");
    const hint = container.querySelector("p");

    expect(label).not.toBeNull();
    expect(input).not.toBeNull();
    expect(hint).not.toBeNull();

    expect(input?.id).toBeTruthy();
    expect(label?.getAttribute("for")).toBe(input?.id);
    expect(hint?.id).toBe(`${input?.id}-hint`);
    expect(input?.getAttribute("aria-describedby")).toBe(hint?.id);
    expect(input?.getAttribute("aria-invalid")).toBeNull();
  });

  it("renders an alert error paragraph, sets aria-invalid, and combines hint and error ids in aria-describedby", async () => {
    const inputRef = createRef<HTMLTextAreaElement>();

    await act(async () => {
      root.render(
        <FormField
          error="A rejection reason is required."
          hint="Required only when rejecting."
          label="Reason"
        >
          <textarea name="reason" ref={inputRef} />
        </FormField>,
      );
    });

    const textarea = container.querySelector("textarea");
    const hint = container.querySelector(".form-field__hint");
    const error = container.querySelector('[role="alert"]');

    expect(textarea).not.toBeNull();
    expect(inputRef.current).toBe(textarea);
    expect(hint).not.toBeNull();
    expect(error).not.toBeNull();
    expect(error?.textContent).toBe("A rejection reason is required.");
    expect(textarea?.getAttribute("aria-invalid")).toBe("true");
    expect(textarea?.getAttribute("aria-describedby")).toBe(`${hint?.id} ${error?.id}`);
  });

  it("merges external describedBy and invalid flags onto the child control", async () => {
    await act(async () => {
      root.render(
        <FormField
          describedBy="form-error-summary"
          hint="Required field."
          id="custom-title"
          invalid
          label="Title"
        >
          <input name="title" type="text" />
        </FormField>,
      );
    });

    const label = container.querySelector("label");
    const input = container.querySelector("input");

    expect(label?.getAttribute("for")).toBe("custom-title");
    expect(input?.id).toBe("custom-title");
    expect(input?.getAttribute("aria-describedby")).toBe("custom-title-hint form-error-summary");
    expect(input?.getAttribute("aria-invalid")).toBe("true");
  });
});
