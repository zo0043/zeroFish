import { afterEach, describe, expect, it, vi } from "vitest";

import type { ServerSession } from "@/server/auth/__init__";

import { createEvent } from "./create-event";

const session: ServerSession = {
  userId: "reviewer@example.com",
  workspaceId: "00000000-0000-0000-0000-000000000001",
  roles: ["portfolio_manager"],
  attributes: {},
  bearerToken: null,
};

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("createEvent", () => {
  it("posts the MVP create payload and returns the accepted event id", async () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        operation_id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        event_id: "11111111-1111-1111-1111-111111111111",
        workflow_id: "event-intake:11111111-1111-1111-1111-111111111111",
        status: "accepted",
      }),
    });

    const uuidFactory = vi.fn().mockReturnValueOnce("22222222-2222-2222-2222-222222222222");

    await expect(
      createEvent({
        title: "Central bank surprise guidance",
        kind: "policy",
        manualHypothesis: "Markets may underprice the second-order rates shock.",
        session,
        fetchImpl,
        uuidFactory,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      eventId: "11111111-1111-1111-1111-111111111111",
      operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
      error: null,
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/events",
      expect.objectContaining({
        method: "POST",
        headers: expect.objectContaining({
          "Content-Type": "application/json",
          "Idempotency-Key": "22222222-2222-2222-2222-222222222222",
        }),
        body: JSON.stringify({
          title: "Central bank surprise guidance",
          kind: "policy",
          manual_hypothesis: "Markets may underprice the second-order rates shock.",
        }),
      }),
    );
  });

  it("returns a form-friendly error when the API rejects the request", async () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const fetchImpl = vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
    });

    await expect(
      createEvent({
        title: "Broken flow",
        kind: "policy",
        session,
        fetchImpl,
        uuidFactory: () => "44444444-4444-4444-4444-444444444444",
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      eventId: null,
      operationId: null,
      error: "Unable to create the event right now.",
    });
  });

  it("returns a form-friendly error without calling the API when the session is missing", async () => {
    const fetchImpl = vi.fn();

    await expect(
      createEvent({
        title: "Broken flow",
        kind: "policy",
        fetchImpl,
        session: null,
        uuidFactory: () => "44444444-4444-4444-4444-444444444444",
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      eventId: null,
      operationId: null,
      error: "Unable to create the event right now.",
    });

    expect(fetchImpl).not.toHaveBeenCalled();
  });
});
