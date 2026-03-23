import { afterEach, describe, expect, it, vi } from "vitest";

import type { ServerSession } from "@/server/auth/__init__";

import { createExperiment } from "./create-experiment";

const session: ServerSession = {
  userId: "reviewer@example.com",
  workspaceId: "00000000-0000-0000-0000-000000000001",
  roles: ["risk_manager"],
  attributes: {},
  bearerToken: null,
};

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("createExperiment", () => {
  it("posts the minimal experiment payload with current version and probability override", async () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({
        event_id: "11111111-1111-1111-1111-111111111111",
        operation_id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
      }),
    });

    await expect(
      createExperiment({
        eventId: "11111111-1111-1111-1111-111111111111",
        versionId: "22222222-2222-2222-2222-222222222222",
        primaryBranchId: "33333333-3333-3333-3333-333333333333",
        name: "Dollar squeeze what-if",
        branchProbability: 0.42,
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      eventId: "11111111-1111-1111-1111-111111111111",
      operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
      error: null,
    });

    expect(fetchImpl).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/events/11111111-1111-1111-1111-111111111111/experiments",
      expect.objectContaining({
        method: "POST",
        headers: expect.objectContaining({
          "Idempotency-Key": expect.any(String),
        }),
        body: JSON.stringify({
          base_version_id: "22222222-2222-2222-2222-222222222222",
          name: "Dollar squeeze what-if",
          branch_probability_overrides: [
            {
              branch_id: "33333333-3333-3333-3333-333333333333",
              probability: 0.42,
            },
          ],
        }),
      }),
    );
  });

  it("returns a page-friendly error when experiment launch fails", async () => {
    vi.stubEnv("AUTH_SESSION_SECRET", "test-session-secret");

    const fetchImpl = vi.fn().mockResolvedValue({ ok: false, status: 503 });

    await expect(
      createExperiment({
        eventId: "11111111-1111-1111-1111-111111111111",
        versionId: "22222222-2222-2222-2222-222222222222",
        primaryBranchId: "33333333-3333-3333-3333-333333333333",
        name: "Dollar squeeze what-if",
        session,
        fetchImpl,
        baseUrl: "http://127.0.0.1:8000",
      }),
    ).resolves.toEqual({
      eventId: null,
      operationId: null,
      error: "Unable to launch the experiment right now.",
    });
  });
});
