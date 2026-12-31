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

    const reasonField = container.querySelector("textarea");
    expect(reasonField).not.toBeNull();
    expect(reasonField?.hasAttribute("required")).toBe(false);
    expect(container.textContent).toContain("Required only when rejecting this advice.");
    expect(reasonField?.getAttribute("aria-invalid")).toBeNull();

    const rejectButton = container.querySelector('[data-action="reject"]');
    expect(rejectButton).not.toBeNull();

    await act(async () => {
      rejectButton?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });

    expect(rejectAction).not.toHaveBeenCalled();
    const alert = container.querySelector('[role="alert"]');
    expect(alert?.textContent).toBe("A rejection reason is required.");
    expect(reasonField?.getAttribute("aria-invalid")).toBe("true");
    expect(reasonField?.getAttribute("aria-describedby")).toContain(alert?.id ?? "");
    expect(document.activeElement).toBe(reasonField);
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
});
