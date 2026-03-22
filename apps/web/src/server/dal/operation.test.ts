import { describe, expect, it, vi } from "vitest";

import type { ServerSession } from "@/server/auth/__init__";

import { getOperationStatus } from "./operation";

const session: ServerSession = {
  userId: "reviewer@example.com",
  workspaceId: "00000000-0000-0000-0000-000000000001",
  roles: ["portfolio_manager"],
  attributes: {},
  bearerToken: null,
};

describe("getOperationStatus", () => {
  it("normalizes operation status data for the status page", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        workspace_id: "99999999-9999-9999-9999-999999999999",
        kind: "event_create",
        target_type: "event",
        target_id: "11111111-1111-1111-1111-111111111111",
        workflow_id: "event-intake:11111111-1111-1111-1111-111111111111",
        status: "accepted",
        stage: "queued",
        progress: 0,
        error_code: null,
        error_message: null,
        requested_by: "workflow-api-operator",
        created_at: "2026-03-19T13:00:00Z",
        updated_at: "2026-03-19T13:00:05Z",
      }),
    });

    await expect(
      getOperationStatus({
        operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      operation: {
        id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        kind: "event_create",
        targetType: "event",
        targetId: "11111111-1111-1111-1111-111111111111",
        workflowId: "event-intake:11111111-1111-1111-1111-111111111111",
        status: "accepted",
        stage: "queued",
        progress: 0,
        errorCode: null,
        errorMessage: null,
        requestedBy: "workflow-api-operator",
        createdAt: "2026-03-19T13:00:00Z",
        updatedAt: "2026-03-19T13:00:05Z",
      },
      error: null,
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/operations/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
      expect.objectContaining({
        cache: "no-store",
      }),
    );
  });

  it("returns a page-friendly error when the operation cannot be loaded", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: false,
      status: 404,
    });

    await expect(
      getOperationStatus({
        operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      operation: null,
      error: "Operation status is temporarily unavailable.",
    });
  });

  it("forwards bearer auth and returns a safe denial state for forbidden operations", async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: false,
      status: 403,
    });

    await expect(
      getOperationStatus({
        operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        session: {
          ...session,
          bearerToken: "token-123",
        },
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      operation: null,
      error: "Operation status is temporarily unavailable.",
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/operations/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
      expect.objectContaining({
        headers: expect.objectContaining({
          Accept: "application/json",
          Authorization: "Bearer token-123",
        }),
      }),
    );
  });

  it("returns a safe empty payload without calling the API when the session is missing", async () => {
    const fetchImpl = vi.fn();

    await expect(
      getOperationStatus({
        operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        fetchImpl,
        session: null,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      operation: null,
      error: "Operation status is temporarily unavailable.",
    });

    expect(fetchImpl).not.toHaveBeenCalled();
  });
});
