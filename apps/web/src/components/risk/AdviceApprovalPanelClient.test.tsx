import React, { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import AdviceApprovalPanelClient from "./AdviceApprovalPanelClient";

describe("AdviceApprovalPanelClient", () => {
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

  it("renders the current review status and applies the approve result", async () => {
    const approveAction = vi.fn().mockResolvedValue({
      advice: {
        id: "advice-1",
        reviewStatus: "approved",
        reviewedBy: "risk-chair",
        reviewedAt: "2026-03-20T12:00:00Z",
      },
      error: null,
    });
    const rejectAction = vi.fn();

    await act(async () => {
      root.render(
        <AdviceApprovalPanelClient
          adviceId="advice-1"
          reviewStatus="draft"
          reviewedBy={null}
          reviewedAt={null}
          approveAction={approveAction}
          rejectAction={rejectAction}
        />,
      );
    });

    expect(container.textContent).toContain("Current review status");
    expect(container.textContent).toContain("draft");

    const approveButton = container.querySelector('[data-action="approve"]');
    expect(approveButton).not.toBeNull();

    await act(async () => {
      approveButton?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });

    expect(approveAction).toHaveBeenCalledOnce();
    expect(container.textContent).toContain("approved");
    expect(container.textContent).toContain("risk-chair");
  });

  it("requires a reason before sending a rejection", async () => {
    const approveAction = vi.fn();
    const rejectAction = vi.fn();

    await act(async () => {
      root.render(
        <AdviceApprovalPanelClient
          adviceId="advice-1"
          reviewStatus="draft"
          reviewedBy={null}
          reviewedAt={null}
          approveAction={approveAction}
          rejectAction={rejectAction}
        />,
      );
    });

    const rejectButton = container.querySelector('[data-action="reject"]');
    expect(rejectButton).not.toBeNull();

    await act(async () => {
      rejectButton?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });

    expect(rejectAction).not.toHaveBeenCalled();
    expect(container.textContent).toContain("A rejection reason is required.");
  });

  it("submits the rejection reason and applies the returned review status", async () => {
    const approveAction = vi.fn();
    const rejectAction = vi.fn().mockResolvedValue({
      advice: {
        id: "advice-1",
        reviewStatus: "rejected",
        reviewedBy: "risk-chair",
        reviewedAt: "2026-03-20T12:30:00Z",
      },
      error: null,
    });

    await act(async () => {
      root.render(
        <AdviceApprovalPanelClient
          adviceId="advice-1"
          reviewStatus="draft"
          reviewedBy={null}
          reviewedAt={null}
          approveAction={approveAction}
          rejectAction={rejectAction}
        />,
      );
    });

    const reasonField = container.querySelector("textarea");
    expect(reasonField).not.toBeNull();
    if (!(reasonField instanceof HTMLTextAreaElement)) {
      throw new Error("Expected a textarea");
    }

    await act(async () => {
      reasonField.value = "Need stronger evidence";
      reasonField.dispatchEvent(new Event("input", { bubbles: true }));
    });

    const rejectButton = container.querySelector('[data-action="reject"]');
    expect(rejectButton).not.toBeNull();

    await act(async () => {
      rejectButton?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });

    expect(rejectAction).toHaveBeenCalledWith("Need stronger evidence");
    expect(container.textContent).toContain("rejected");
    expect(container.textContent).toContain("risk-chair");
    expect(reasonField.value).toBe("");
  });

  it("mounts persistent polite and assertive live regions and updates aria-busy during approval", async () => {
    let resolveApprove: ((value: {
      advice: {
        id: string;
        reviewStatus: string;
        reviewedBy: string | null;
        reviewedAt: string | null;
      };
      error: null;
    }) => void) | null = null;

    const approveAction = vi.fn(
      () =>
        new Promise<{
          advice: {
            id: string;
            reviewStatus: string;
            reviewedBy: string | null;
            reviewedAt: string | null;
          };
          error: null;
        }>((resolve) => {
          resolveApprove = resolve;
        }),
    );
    const rejectAction = vi.fn();

    await act(async () => {
      root.render(
        <AdviceApprovalPanelClient
          adviceId="advice-1"
          reviewStatus="draft"
          reviewedBy={null}
          reviewedAt={null}
          approveAction={approveAction}
          rejectAction={rejectAction}
        />,
      );
    });

    const panel = container.querySelector(".advice-approval-panel");
    const statusRegion = container.querySelector('[role="status"]');
    const errorWrapper = container.querySelector('[aria-live="assertive"]');

    expect(panel?.getAttribute("aria-busy")).toBe("false");
    expect(statusRegion).not.toBeNull();
    expect(statusRegion?.getAttribute("aria-live")).toBe("polite");
    expect(statusRegion?.getAttribute("aria-atomic")).toBe("true");
    expect(statusRegion?.textContent).toBe("");
    expect(errorWrapper).not.toBeNull();
    expect(errorWrapper?.getAttribute("aria-atomic")).toBe("true");
    expect(container.querySelector('[role="alert"]')).toBeNull();

    const approveButton = container.querySelector('[data-action="approve"]') as HTMLButtonElement;
    approveButton.focus();
    expect(document.activeElement).toBe(approveButton);

    await act(async () => {
      approveButton.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });

    expect(panel?.getAttribute("aria-busy")).toBe("true");
    expect(statusRegion?.textContent).toBe("Updating review status...");

    await act(async () => {
      resolveApprove?.({
        advice: {
          id: "advice-1",
          reviewStatus: "approved",
          reviewedBy: "risk-chair",
          reviewedAt: "2026-03-20T12:00:00Z",
        },
        error: null,
      });
    });

    expect(panel?.getAttribute("aria-busy")).toBe("false");
    expect(statusRegion?.textContent).toBe("Review status updated to approved by risk-chair.");
    expect(document.activeElement).toBe(approveButton);
  });

  it("announces validation and server errors via StatusBanner with role=alert without shifting focus", async () => {
    const approveAction = vi.fn().mockResolvedValue({
      advice: null,
      error: "Unable to approve advice right now.",
    });
    const rejectAction = vi.fn();

    await act(async () => {
      root.render(
        <AdviceApprovalPanelClient
          adviceId="advice-1"
          reviewStatus="draft"
          reviewedBy={null}
          reviewedAt={null}
          approveAction={approveAction}
          rejectAction={rejectAction}
        />,
      );
    });

    const errorWrapper = container.querySelector('[aria-live="assertive"]');
    expect(errorWrapper).not.toBeNull();

    const rejectButton = container.querySelector('[data-action="reject"]') as HTMLButtonElement;
    rejectButton.focus();

    await act(async () => {
      rejectButton.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });

    const validationAlert = errorWrapper?.querySelector('[role="alert"]');
    expect(validationAlert).not.toBeNull();
    expect(validationAlert?.getAttribute("aria-live")).toBe("assertive");
    expect(validationAlert?.getAttribute("aria-atomic")).toBe("true");
    expect(validationAlert?.className).toBe("event-home__alert");
    expect(validationAlert?.textContent).toBe("A rejection reason is required.");
    expect(document.activeElement).toBe(rejectButton);

    const approveButton = container.querySelector('[data-action="approve"]') as HTMLButtonElement;
    approveButton.focus();

    await act(async () => {
      approveButton.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });

    const serverAlert = errorWrapper?.querySelector('[role="alert"]');
    expect(serverAlert?.textContent).toBe("Unable to approve advice right now.");
    expect(document.activeElement).toBe(approveButton);
  });
});
