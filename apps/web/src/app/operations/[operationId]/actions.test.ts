import { beforeEach, describe, expect, it, vi } from "vitest";

const { redirectMock } = vi.hoisted(() => ({
  redirectMock: vi.fn((path: string) => {
    throw new Error(`REDIRECT:${path}`);
  }),
}));

vi.mock("next/navigation", () => ({
  redirect: redirectMock,
}));

vi.mock("@/server/dal/cancel-operation", () => ({
  cancelOperation: vi.fn(),
}));

import { submitCancelOperation } from "./actions";
import { cancelOperation } from "@/server/dal/cancel-operation";

const cancelOperationMock = vi.mocked(cancelOperation);

describe("submitCancelOperation", () => {
  beforeEach(() => {
    redirectMock.mockClear();
    cancelOperationMock.mockReset();
  });

  it("redirects back to the operation page when cancel succeeds", async () => {
    cancelOperationMock.mockResolvedValue({
      operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
      eventId: "11111111-1111-1111-1111-111111111111",
      status: "cancelled",
      error: null,
    });

    await expect(submitCancelOperation("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")).rejects.toThrow(
      "REDIRECT:/operations/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
    );
  });

  it("redirects back with an error query when cancel fails", async () => {
    cancelOperationMock.mockResolvedValue({
      operationId: null,
      eventId: null,
      status: null,
      error: "Unable to cancel the operation right now.",
    });

    await expect(submitCancelOperation("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")).rejects.toThrow(
      "REDIRECT:/operations/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa?error=Unable+to+cancel+the+operation+right+now.",
    );
  });
});
