import { describe, expect, it, vi } from "vitest";

import type { ServerSession } from "@/server/auth/__init__";

import { cancelOperation } from "./cancel-operation";

const session: ServerSession = {
  userId: "reviewer@example.com",
  workspaceId: "00000000-0000-0000-0000-000000000001",
  roles: ["portfolio_manager"],
  attributes: {},
  bearerToken: null,
};

describe("cancelOperation", () => {
  it("posts to the cancel endpoint and returns the updated operation status", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        operation_id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        event_id: "11111111-1111-1111-1111-111111111111",
        workflow_id: "event-intake:11111111-1111-1111-1111-111111111111",
        status: "cancelled",
      }),
    });

    await expect(
      cancelOperation({
        operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
      eventId: "11111111-1111-1111-1111-111111111111",
      status: "cancelled",
      error: null,
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/operations/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa/cancel",
      expect.objectContaining({
        method: "POST",
      }),
    );
  });

  it("returns a page-friendly error when the cancel request fails", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: false,
      status: 409,
    });

    await expect(
      cancelOperation({
        operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      operationId: null,
      eventId: null,
      status: null,
      error: "Unable to cancel the operation right now.",
    });
  });

  it("returns a page-friendly error without calling the API when the session is missing", async () => {
    const fetchImpl = vi.fn();

    await expect(
      cancelOperation({
        operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        fetchImpl,
        session: null,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      operationId: null,
      eventId: null,
      status: null,
      error: "Unable to cancel the operation right now.",
    });

    expect(fetchImpl).not.toHaveBeenCalled();
  });
});
