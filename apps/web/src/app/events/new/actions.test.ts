import { beforeEach, describe, expect, it, vi } from "vitest";

const { redirectMock } = vi.hoisted(() => ({
  redirectMock: vi.fn((path: string) => {
    throw new Error(`REDIRECT:${path}`);
  }),
}));

vi.mock("next/navigation", () => ({
  redirect: redirectMock,
}));

vi.mock("@/server/dal/create-event", () => ({
  createEvent: vi.fn(),
}));

import { submitCreateEvent } from "./actions";
import { createEvent } from "@/server/dal/create-event";

const createEventMock = vi.mocked(createEvent);

describe("submitCreateEvent", () => {
  beforeEach(() => {
    redirectMock.mockClear();
    createEventMock.mockReset();
  });

  it("redirects to the new dashboard when event creation succeeds", async () => {
    createEventMock.mockResolvedValue({
      eventId: "11111111-1111-1111-1111-111111111111",
      operationId: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
      error: null,
    });

    const formData = new FormData();
    formData.set("title", "Central bank surprise guidance");
    formData.set("kind", "policy");
    formData.set("manualHypothesis", "Rates shock spillover");

    await expect(submitCreateEvent(formData)).rejects.toThrow(
      "REDIRECT:/operations/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
    );
  });

  it("redirects back to the form with an error when the create call fails", async () => {
    createEventMock.mockResolvedValue({
      eventId: null,
      operationId: null,
      error: "Unable to create the event right now.",
    });

    const formData = new FormData();
    formData.set("title", "Broken flow");
    formData.set("kind", "policy");

    await expect(submitCreateEvent(formData)).rejects.toThrow(
      "REDIRECT:/events/new?error=Unable+to+create+the+event+right+now.",
    );
  });
});
