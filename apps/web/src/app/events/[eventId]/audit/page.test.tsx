import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

import EventAuditPage, { generateMetadata } from "./page";
import { resolveServerSession } from "@/server/auth/__init__";
import { getEventAudit } from "@/server/dal/audit";

vi.mock("@/server/auth/__init__", () => ({
  resolveServerSession: vi.fn(),
}));

vi.mock("@/server/dal/audit", () => ({
  getEventAudit: vi.fn(),
}));

const getEventAuditMock = vi.mocked(getEventAudit);
const resolveServerSessionMock = vi.mocked(resolveServerSession);

describe("EventAuditPage", () => {
  beforeEach(() => {
    getEventAuditMock.mockReset();
    resolveServerSessionMock.mockReset();
    resolveServerSessionMock.mockResolvedValue({
      userId: "reviewer@example.com",
      workspaceId: "00000000-0000-0000-0000-000000000001",
      roles: ["risk_manager"],
      attributes: {},
      bearerToken: null,
    });
  });

  it("renders version references and action log entries for authorized users", async () => {
    getEventAuditMock.mockResolvedValue({
      audit: {
        eventId: "11111111-1111-1111-1111-111111111111",
        versionReferences: [
          {
            key: "event_version_id",
            value: "22222222-2222-2222-2222-222222222222",
          },
        ],
        entries: [
          {
            id: "33333333-3333-3333-3333-333333333333",
            action: "advice.rejected",
            actorType: "user",
            actorId: "risk-reviewer",
            targetType: "advice",
            targetId: "44444444-4444-4444-4444-444444444444",
            reason: "Need stronger evidence",
            correlationId: "corr-123",
            operationId: "55555555-5555-5555-5555-555555555555",
            workspaceId: "00000000-0000-0000-0000-000000000001",
            createdAt: "2026-03-20T12:00:00Z",
            metadata: [
              {
                key: "reason",
                value: "Need stronger evidence",
              },
            ],
          },
        ],
        hasMore: false,
        nextCursor: null,
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await EventAuditPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).toContain("Event audit");
    expect(markup).toContain("Version references");
    expect(markup).toContain("Action log");
    expect(markup).toContain("22222222-2222-2222-2222-222222222222");
    expect(markup).toContain("Need stronger evidence");
    expect(markup).toContain("advice rejected");
  });

  it("renders the unauthorized boundary and skips the DAL when the user lacks audit permission", async () => {
    resolveServerSessionMock.mockResolvedValue({
      userId: "reviewer@example.com",
      workspaceId: "00000000-0000-0000-0000-000000000001",
      roles: ["researcher"],
      attributes: {},
      bearerToken: null,
    });

    const markup = renderToStaticMarkup(
      await EventAuditPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).toContain("Access denied");
    expect(getEventAuditMock).not.toHaveBeenCalled();
  });

  it("renders a recoverable unavailable state when the audit feed cannot be loaded", async () => {
    getEventAuditMock.mockResolvedValue({
      audit: null,
      error: "Event audit is temporarily unavailable.",
    });

    const markup = renderToStaticMarkup(
      await EventAuditPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).toContain("Audit unavailable");
    expect(markup).toContain("Event audit is temporarily unavailable.");
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111/workbench"');
  });

  it("generates audit trail metadata with eventId without calling the audit DAL", async () => {
    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    ).resolves.toEqual({ title: "11111111-1111-1111-1111-111111111111 | Event audit trail" });

    expect(getEventAuditMock).not.toHaveBeenCalled();
  });

  it("returns Access denied metadata when session is missing or lacks audit permission", async () => {
    resolveServerSessionMock.mockResolvedValueOnce(null);

    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    ).resolves.toEqual({ title: "Access denied" });

    resolveServerSessionMock.mockResolvedValueOnce({
      userId: "researcher@example.com",
      workspaceId: "00000000-0000-0000-0000-000000000001",
      roles: ["researcher"],
      attributes: {},
      bearerToken: null,
    });

    await expect(
      generateMetadata({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    ).resolves.toEqual({ title: "Access denied" });

    expect(getEventAuditMock).not.toHaveBeenCalled();
  });
});
