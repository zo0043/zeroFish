import { beforeEach, describe, expect, it, vi } from "vitest";

const { redirectMock } = vi.hoisted(() => ({
  redirectMock: vi.fn((path: string) => {
    throw new Error(`REDIRECT:${path}`);
  }),
}));

vi.mock("next/navigation", () => ({
  redirect: redirectMock,
}));

vi.mock("@/server/dal/create-experiment", () => ({
  createExperiment: vi.fn(),
}));

import { launchExperimentAction, type LaunchExperimentActionState } from "./actions";
import { createExperiment } from "@/server/dal/create-experiment";

const createExperimentMock = vi.mocked(createExperiment);

const initialState: LaunchExperimentActionState = {
  values: { name: "", branchProbability: "" },
  fieldErrors: {},
  formError: null,
};

describe("launchExperimentAction", () => {
  beforeEach(() => {
    redirectMock.mockClear();
    createExperimentMock.mockReset();
  });

  it("returns a structured field error when experiment name is empty", async () => {
    const formData = new FormData();
    formData.set("name", "   ");
    formData.set("branchProbability", "0.45");

    const result = await launchExperimentAction("event-1", "version-1", "branch-1", initialState, formData);

    expect(createExperimentMock).not.toHaveBeenCalled();
    expect(result).toEqual({
      values: { name: "   ", branchProbability: "0.45" },
      fieldErrors: { name: "Experiment name is required." },
      formError: null,
    });
  });

  it("returns a structured field error when branchProbability is out of range", async () => {
    const formData = new FormData();
    formData.set("name", "Liquidity stress");
    formData.set("branchProbability", "1.5");

    const result = await launchExperimentAction("event-1", "version-1", "branch-1", initialState, formData);

    expect(createExperimentMock).not.toHaveBeenCalled();
    expect(result).toEqual({
      values: { name: "Liquidity stress", branchProbability: "1.5" },
      fieldErrors: {
        branchProbability: "Primary branch probability must be a decimal between 0 and 1.",
      },
      formError: null,
    });
  });

  it("returns both field errors when name is blank and probability is invalid", async () => {
    const formData = new FormData();
    formData.set("name", "");
    formData.set("branchProbability", "-0.2");

    const result = await launchExperimentAction("event-1", "version-1", "branch-1", initialState, formData);

    expect(createExperimentMock).not.toHaveBeenCalled();
    expect(result.fieldErrors.name).toBe("Experiment name is required.");
    expect(result.fieldErrors.branchProbability).toBe(
      "Primary branch probability must be a decimal between 0 and 1.",
    );
    expect(result.formError).toBeNull();
  });

  it("returns a form-level error when createExperiment fails or returns no operationId", async () => {
    createExperimentMock.mockResolvedValue({
      eventId: null,
      operationId: null,
      error: "Unable to launch the experiment right now.",
    });

    const formData = new FormData();
    formData.set("name", "Dollar squeeze what-if");
    formData.set("branchProbability", "0.65");

    const result = await launchExperimentAction("event-1", "version-1", "branch-1", initialState, formData);

    expect(createExperimentMock).toHaveBeenCalledWith({
      eventId: "event-1",
      versionId: "version-1",
      primaryBranchId: "branch-1",
      name: "Dollar squeeze what-if",
      branchProbability: 0.65,
    });
    expect(result).toEqual({
      values: { name: "Dollar squeeze what-if", branchProbability: "0.65" },
      fieldErrors: {},
      formError: "Unable to launch the experiment right now.",
    });
  });

  it("redirects to the operation detail page when createExperiment returns an operationId", async () => {
    createExperimentMock.mockResolvedValue({
      eventId: "event-1",
      operationId: "op-123",
      error: null,
    });

    const formData = new FormData();
    formData.set("name", "Dollar squeeze what-if");
    formData.set("branchProbability", "0.5");

    await expect(
      launchExperimentAction("event-1", "version-1", "branch-1", initialState, formData),
    ).rejects.toThrow("REDIRECT:/operations/op-123");
  });
});
