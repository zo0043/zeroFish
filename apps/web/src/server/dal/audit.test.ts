import { describe, expect, it, vi } from "vitest";

import { getEventAudit } from "./audit";

describe("getEventAudit", () => {
  it("normalizes event audit entries into a safe timeline DTO", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        items: [
          {
            id: "11111111-1111-1111-1111-111111111111",
            action: "event.evidence.attached",
            actor_type: "user",
            actor_id: "alice",
            target_type: "event",
            target_id: "evt-1",
            metadata: {
              manual_entry_count: 1,
              replay_requested: true,
              branch_ids: ["branch-1", "branch-2"],
            },
            created_at: "2026-03-19T07:00:00Z",
          },
        ],
        meta: {
          has_more: true,
          next_cursor: "cursor-2",
        },
      }),
    });

    await expect(
      getEventAudit({
        eventId: "11111111-1111-1111-1111-111111111111",
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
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
                key: "replay_requested",
                value: "true",
              },
              {
                key: "branch_ids",
                value: '["branch-1","branch-2"]',
              },
            ],
            createdAt: "2026-03-19T07:00:00Z",
          },
        ],
        page: {
          hasMore: true,
          nextCursor: "cursor-2",
        },
      },
      error: null,
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/events/11111111-1111-1111-1111-111111111111/audit",
      expect.objectContaining({
        cache: "no-store",
      }),
    );
  });

  it("returns a page-friendly error payload when the audit feed is unavailable", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: false,
      status: 503,
    });

    await expect(
      getEventAudit({
        eventId: "11111111-1111-1111-1111-111111111111",
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      audit: null,
      error: "Event audit is temporarily unavailable.",
    });
  });

  it("returns a page-friendly error payload when the audit request throws", async () => {
    const fetchImpl = vi.fn().mockRejectedValue(new Error("gateway timeout"));

    await expect(
      getEventAudit({
        eventId: "11111111-1111-1111-1111-111111111111",
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      audit: null,
      error: "Event audit is temporarily unavailable.",
    });
  });
});
