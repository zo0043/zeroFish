import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

import EventAuditPage from "./page";
import { getEventAudit } from "@/server/dal/audit";

vi.mock("@/server/dal/audit", () => ({
  getEventAudit: vi.fn(),
}));

const getEventAuditMock = vi.mocked(getEventAudit);

describe("EventAuditPage", () => {
  beforeEach(() => {
    getEventAuditMock.mockReset();
  });

  it("renders the audit timeline for an event", async () => {
    getEventAuditMock.mockResolvedValue({
      audit: {
        items: [
          {
            id: "11111111-1111-1111-1111-111111111111",
            action: "event.evidence.attached",
            actorType: "user",
            actorId: "alice",
            targetType: "event",
            targetId: "evt-1",
            metadata: [
              {
                key: "manual_entry_count",
                value: "1",
              },
              {
                key: "source_type",
                value: "research",
              },
            ],
            createdAt: "2026-03-19T07:00:00Z",
          },
          {
            id: "22222222-2222-2222-2222-222222222222",
            action: "event.replayed",
            actorType: "workflow",
            actorId: "worker",
            targetType: "version",
            targetId: "ver-2",
            metadata: [],
            createdAt: "2026-03-19T08:15:00Z",
          },
        ],
        page: {
          hasMore: true,
          nextCursor: "cursor-2",
        },
      },
      error: null,
    });

    const markup = renderToStaticMarkup(
      await EventAuditPage({
        params: Promise.resolve({ eventId: "11111111-1111-1111-1111-111111111111" }),
      }),
    );

    expect(markup).toContain("Event audit");
    expect(markup).toContain("Audit timeline");
    expect(markup).toContain("event.evidence.attached");
    expect(markup).toContain("event.replayed");
    expect(markup).toContain("manual entry count");
    expect(markup).toContain("workflow");
    expect(markup).toContain('href="/events/11111111-1111-1111-1111-111111111111"');
    expect(markup).toContain("Additional audit records are available from the backend cursor.");
  });

  it("renders a recoverable error state when the audit feed cannot be loaded", async () => {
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
    expect(markup).toContain("Return to dashboard");
  });
});
