import { describe, expect, it, vi } from "vitest";

import type { ServerSession } from "@/server/auth/__init__";

import { getEventAudit } from "./audit";

const reviewerSession: ServerSession = {
  userId: "reviewer@example.com",
  workspaceId: "00000000-0000-0000-0000-000000000001",
  roles: ["risk_manager"],
  attributes: {},
  bearerToken: null,
};

describe("getEventAudit", () => {
  it("normalizes the audit feed into page-safe DTOs", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        items: [
          {
            id: "11111111-1111-1111-1111-111111111111",
            action: "advice.rejected",
            actor_type: "user",
            actor_id: "risk-reviewer",
            target_type: "advice",
            target_id: "22222222-2222-2222-2222-222222222222",
            metadata: {
              reason: "Need stronger evidence",
              event_version_id: "33333333-3333-3333-3333-333333333333",
              operation_id: "44444444-4444-4444-4444-444444444444",
              correlation_id: "corr-123",
              workspace_id: "00000000-0000-0000-0000-000000000001",
              ignored_object: { nested: true },
            },
            created_at: "2026-03-20T12:00:00Z",
          },
        ],
        meta: {
          next_cursor: null,
          has_more: false,
        },
      }),
    });

    await expect(
      getEventAudit({
        eventId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        session: reviewerSession,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      audit: {
        eventId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        entries: [
          {
            id: "11111111-1111-1111-1111-111111111111",
            action: "advice.rejected",
            actorType: "user",
            actorId: "risk-reviewer",
            targetType: "advice",
            targetId: "22222222-2222-2222-2222-222222222222",
            reason: "Need stronger evidence",
            correlationId: "corr-123",
            operationId: "44444444-4444-4444-4444-444444444444",
            workspaceId: "00000000-0000-0000-0000-000000000001",
            createdAt: "2026-03-20T12:00:00Z",
            metadata: [
              {
                key: "reason",
                value: "Need stronger evidence",
              },
              {
                key: "event_version_id",
                value: "33333333-3333-3333-3333-333333333333",
              },
              {
                key: "operation_id",
                value: "44444444-4444-4444-4444-444444444444",
              },
              {
                key: "correlation_id",
                value: "corr-123",
              },
              {
                key: "workspace_id",
                value: "00000000-0000-0000-0000-000000000001",
              },
            ],
          },
        ],
        versionReferences: [
          {
            key: "event_version_id",
            value: "33333333-3333-3333-3333-333333333333",
          },
        ],
        hasMore: false,
        nextCursor: null,
      },
      error: null,
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/events/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa/audit",
      expect.objectContaining({
        cache: "no-store",
      }),
    );
  });

  it("does not call the API when the session cannot view audit", async () => {
    const fetchImpl = vi.fn();

    await expect(
      getEventAudit({
        eventId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        session: {
          ...reviewerSession,
          roles: ["researcher"],
        },
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      audit: null,
      error: "Event audit is temporarily unavailable.",
    });

    expect(fetchImpl).not.toHaveBeenCalled();
  });

  it("forwards bearer auth when the session resolves from a signed-in operator", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        items: [],
        meta: {
          next_cursor: null,
          has_more: false,
        },
      }),
    });

    await expect(
      getEventAudit({
        eventId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        session: {
          ...reviewerSession,
          bearerToken: "token-123",
        },
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      audit: {
        eventId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        entries: [],
        versionReferences: [],
        hasMore: false,
        nextCursor: null,
      },
      error: null,
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/events/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa/audit",
      expect.objectContaining({
        headers: expect.objectContaining({
          Accept: "application/json",
          Authorization: "Bearer token-123",
        }),
      }),
    );
  });

  it("returns a safe error payload when the backend denies the audit request", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: false,
      status: 403,
    });

    await expect(
      getEventAudit({
        eventId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        session: reviewerSession,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      audit: null,
      error: "Event audit is temporarily unavailable.",
    });
  });

  it("returns a safe error payload when the session is missing", async () => {
    const fetchImpl = vi.fn();

    await expect(
      getEventAudit({
        eventId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        session: null,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      audit: null,
      error: "Event audit is temporarily unavailable.",
    });

    expect(fetchImpl).not.toHaveBeenCalled();
  });
});
