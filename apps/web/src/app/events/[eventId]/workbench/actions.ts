"use server";

import { redirect } from "next/navigation";

import { routes } from "@/lib/routes";
import { createExperiment } from "@/server/dal/create-experiment";

export type LaunchExperimentActionState = {
  values: {
    name: string;
    branchProbability: string;
  };
  fieldErrors: {
    name?: string;
    branchProbability?: string;
  };
  formError: string | null;
};

export async function launchExperimentAction(
  eventId: string,
  versionId: string,
  primaryBranchId: string,
  _prevState: LaunchExperimentActionState,
  formData: FormData,
): Promise<LaunchExperimentActionState> {
  const rawName = String(formData.get("name") ?? "");
  const name = rawName.trim();
  const probabilityRaw = String(formData.get("branchProbability") ?? "").trim();
  const branchProbability = probabilityRaw ? Number(probabilityRaw) : null;

  const fieldErrors: LaunchExperimentActionState["fieldErrors"] = {};

  if (!name) {
    fieldErrors.name = "Experiment name is required.";
  }

  if (
    probabilityRaw &&
    (branchProbability === null ||
      !Number.isFinite(branchProbability) ||
      branchProbability < 0 ||
      branchProbability > 1)
  ) {
    fieldErrors.branchProbability = "Primary branch probability must be a decimal between 0 and 1.";
  }

  if (fieldErrors.name || fieldErrors.branchProbability) {
    return {
      values: {
        name: rawName,
        branchProbability: probabilityRaw,
      },
      fieldErrors,
      formError: null,
    };
  }

  const result = await createExperiment({
    eventId,
    versionId,
    primaryBranchId,
    name,
    branchProbability,
  });

  if (result.operationId) {
    redirect(routes.operationDetail(result.operationId));
  }

  return {
    values: {
      name: rawName,
      branchProbability: probabilityRaw,
    },
    fieldErrors: {},
    formError: result.error ?? "Unable to launch the experiment right now.",
  };
}
