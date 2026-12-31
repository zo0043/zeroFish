import React, { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import ExperimentLaunchForm from "./ExperimentLaunchForm";
import type { LaunchExperimentActionState } from "./actions";

describe("ExperimentLaunchForm", () => {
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

  it("renders visible helper text for name and branchProbability linked via aria-describedby", async () => {
    const action = vi.fn<
      (prev: LaunchExperimentActionState, formData: FormData) => Promise<LaunchExperimentActionState>
    >();

    await act(async () => {
      root.render(<ExperimentLaunchForm action={action} defaultBranchProbability={0.82} />);
    });

    const nameInput = container.querySelector<HTMLInputElement>('input[name="name"]');
    const probabilityInput = container.querySelector<HTMLInputElement>('input[name="branchProbability"]');

    expect(nameInput).not.toBeNull();
    expect(probabilityInput).not.toBeNull();
    expect(probabilityInput?.value).toBe("0.82");
    expect(container.textContent).toContain("Required. Enter a descriptive name for this experiment.");
    expect(container.textContent).toContain("Optional. Enter a decimal between 0 and 1 in steps of 0.01.");
    expect(nameInput?.getAttribute("aria-describedby")).toBe(`${nameInput?.id}-hint`);
    expect(probabilityInput?.getAttribute("aria-describedby")).toBe(`${probabilityInput?.id}-hint`);
  });

  it("preserves typed values and renders linked inline field errors without competing alerts", async () => {
    const action = vi.fn<
      (prev: LaunchExperimentActionState, formData: FormData) => Promise<LaunchExperimentActionState>
    >().mockResolvedValue({
      values: { name: "", branchProbability: "1.8" },
      fieldErrors: {
        name: "Experiment name is required.",
        branchProbability: "Primary branch probability must be a decimal between 0 and 1.",
      },
      formError: null,
    });

    await act(async () => {
      root.render(<ExperimentLaunchForm action={action} defaultBranchProbability={0.5} />);
    });

    const probabilityInput = container.querySelector<HTMLInputElement>('input[name="branchProbability"]');
    const form = container.querySelector("form");
    expect(probabilityInput).not.toBeNull();
    expect(form).not.toBeNull();

    await act(async () => {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
      setter?.call(probabilityInput, "1.8");
      probabilityInput?.dispatchEvent(new Event("input", { bubbles: true }));
    });

    await act(async () => {
      form?.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    });

    const nameInput = container.querySelector<HTMLInputElement>('input[name="name"]');
    const alerts = container.querySelectorAll('[role="alert"]');

    expect(action).toHaveBeenCalledOnce();
    expect(probabilityInput?.value).toBe("1.8");
    expect(nameInput?.getAttribute("aria-invalid")).toBe("true");
    expect(probabilityInput?.getAttribute("aria-invalid")).toBe("true");
    expect(nameInput?.getAttribute("aria-describedby")).toContain(`${nameInput?.id}-error`);
    expect(probabilityInput?.getAttribute("aria-describedby")).toContain(`${probabilityInput?.id}-error`);
    expect(alerts).toHaveLength(1);
    expect(alerts[0]?.textContent).toBe("Experiment name is required.");
    expect(document.activeElement).toBe(nameInput);
  });

  it("displays a form-level alert and preserves user input when the API fails", async () => {
    const action = vi.fn<
      (prev: LaunchExperimentActionState, formData: FormData) => Promise<LaunchExperimentActionState>
    >().mockResolvedValue({
      values: { name: "Dollar squeeze", branchProbability: "0.65" },
      fieldErrors: {},
      formError: "Unable to launch the experiment right now.",
    });

    await act(async () => {
      root.render(<ExperimentLaunchForm action={action} defaultBranchProbability={0.65} />);
    });

    const nameInput = container.querySelector<HTMLInputElement>('input[name="name"]');
    const form = container.querySelector("form");

    await act(async () => {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
      setter?.call(nameInput, "Dollar squeeze");
      nameInput?.dispatchEvent(new Event("input", { bubbles: true }));
    });

    await act(async () => {
      form?.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    });

    const alert = container.querySelector('[role="alert"]');
    expect(alert?.textContent).toBe("Unable to launch the experiment right now.");
    expect(form?.getAttribute("aria-describedby")).toBe("experiment-launch-form-error");
    expect(nameInput?.value).toBe("Dollar squeeze");
  });
});
