import React, { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { Providers } from "@/app/providers";
import type { EventWorkbenchViewModel } from "@/server/dal/workbench";
import { AdviceApprovalPanelClient } from "./AdviceApprovalPanelClient";

vi.mock("next/navigation", () => ({
  usePathname: vi.fn(),
  useRouter: vi.fn(),
}));

import { usePathname, useRouter } from "next/navigation";

type AdviceSummaryItem = EventWorkbenchViewModel["adviceSummary"][number];

function createAdvice(overrides: Partial<AdviceSummaryItem> = {}): AdviceSummaryItem {
  return {
    id: "44444444-4444-4444-4444-444444444444",
    type: "defense",
    title: "Stay defensive in front-end duration",
    confidence: 0.79,
    reviewStatus: "review_required",
    ...overrides,
  };
}

function setTextareaValue(element: HTMLTextAreaElement, value: string) {
  const valueSetter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value")?.set;
  valueSetter?.call(element, value);
  element.dispatchEvent(new Event("input", { bubbles: true }));
}

describe("AdviceApprovalPanelClient", () => {
  let container: HTMLDivElement;
  let root: Root;
  let fetchMock: ReturnType<typeof vi.fn>;
  const usePathnameMock = vi.mocked(usePathname);
  const useRouterMock = vi.mocked(useRouter);

  beforeEach(() => {
    (globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    vi.stubGlobal("crypto", {
      randomUUID: vi.fn(() => "review-key-1"),
    });
    usePathnameMock.mockReset();
    useRouterMock.mockReset();
    usePathnameMock.mockReturnValue("/events/11111111-1111-1111-1111-111111111111/workbench");
    useRouterMock.mockReturnValue({ refresh: vi.fn() } as never);
  });

  afterEach(async () => {
    await act(async () => {
      root.unmount();
    });
    container.remove();
    vi.unstubAllGlobals();
    delete (globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT;
  });

  it("stays hidden when the current session cannot review advice", async () => {
    await act(async () => {
      root.render(
        <Providers
          initialSession={{
            userId: "researcher-1",
            workspaceId: "workspace-1",
            roles: ["researcher"],
            attributes: {},
          }}
        >
          <AdviceApprovalPanelClient
            advice={createAdvice()}
            eventId="11111111-1111-1111-1111-111111111111"
            versionId="22222222-2222-2222-2222-222222222222"
          />
        </Providers>,
      );
    });

    expect(container.textContent).not.toContain("Review controls");
  });

  it("approves advice and updates the visible review status", async () => {
    fetchMock
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          items: [
            {
              id: "44444444-4444-4444-4444-444444444444",
              output_mode: "research",
            },
          ],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: vi.fn().mockResolvedValue({
          review_status: "approved",
        }),
      });

    await act(async () => {
      root.render(
        <Providers
          initialSession={{
            userId: "risk-1",
            workspaceId: "workspace-1",
            roles: ["risk_manager"],
            attributes: {},
          }}
        >
          <AdviceApprovalPanelClient
            advice={createAdvice()}
            eventId="11111111-1111-1111-1111-111111111111"
            versionId="22222222-2222-2222-2222-222222222222"
          />
        </Providers>,
      );
    });

    const approveButton = container.querySelector('button[data-action="approve"]');
    expect(approveButton).not.toBeNull();

    await act(async () => {
      approveButton?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });

    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "http://127.0.0.1:8000/api/v1/events/11111111-1111-1111-1111-111111111111/advice?version_id=22222222-2222-2222-2222-222222222222",
      expect.objectContaining({
        headers: expect.objectContaining({
          Accept: "application/json",
        }),
      }),
    );
    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "http://127.0.0.1:8000/api/v1/advice/44444444-4444-4444-4444-444444444444/approve",
      expect.objectContaining({
        method: "POST",
        headers: expect.objectContaining({
          "Content-Type": "application/json",
          "Idempotency-Key": "review-key-1",
        }),
        body: JSON.stringify({
          output_mode: "research",
        }),
      }),
    );
    expect(container.textContent).toContain("approved");
  });

  it("requires a reason before rejecting advice", async () => {
    await act(async () => {
      root.render(
        <Providers
          initialSession={{
            userId: "risk-1",
            workspaceId: "workspace-1",
            roles: ["risk_manager"],
            attributes: {},
          }}
        >
          <AdviceApprovalPanelClient
            advice={createAdvice({ reviewStatus: "draft" })}
            eventId="11111111-1111-1111-1111-111111111111"
            versionId="22222222-2222-2222-2222-222222222222"
          />
        </Providers>,
      );
    });

    const rejectButton = container.querySelector('button[data-action="reject"]');
    expect(rejectButton).not.toBeNull();

    await act(async () => {
      rejectButton?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });

    expect(fetchMock).not.toHaveBeenCalled();
    expect(container.textContent).toContain("Enter a reason before rejecting this advice.");
  });

  it("rejects advice, sends the entered reason, and updates the visible review status", async () => {
    fetchMock.mockResolvedValueOnce({
      ok: true,
      json: vi.fn().mockResolvedValue({
        review_status: "rejected",
      }),
    });

    await act(async () => {
      root.render(
        <Providers
          initialSession={{
            userId: "risk-1",
            workspaceId: "workspace-1",
            roles: ["risk_manager"],
            attributes: {},
          }}
        >
          <AdviceApprovalPanelClient
            advice={createAdvice({ reviewStatus: "review_required" })}
            eventId="11111111-1111-1111-1111-111111111111"
            versionId="22222222-2222-2222-2222-222222222222"
          />
        </Providers>,
      );
    });

    const textarea = container.querySelector("textarea");
    const rejectButton = container.querySelector('button[data-action="reject"]');

    expect(textarea).not.toBeNull();
    expect(rejectButton).not.toBeNull();

    await act(async () => {
      if (textarea instanceof HTMLTextAreaElement) {
        setTextareaValue(textarea, "Thesis conflicts with current liquidity conditions.");
      }
    });

    await act(async () => {
      rejectButton?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });

    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/advice/44444444-4444-4444-4444-444444444444/reject",
      expect.objectContaining({
        method: "POST",
        headers: expect.objectContaining({
          "Content-Type": "application/json",
          "Idempotency-Key": "review-key-1",
        }),
        body: JSON.stringify({
          reason: "Thesis conflicts with current liquidity conditions.",
        }),
      }),
    );
    expect(container.textContent).toContain("rejected");
  });
});
