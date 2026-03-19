"use server";

import { redirect } from "next/navigation";

import { cancelOperation } from "@/server/dal/cancel-operation";

export async function submitCancelOperation(operationId: string) {
  const result = await cancelOperation({ operationId });

  if (result.operationId) {
    redirect(`/operations/${result.operationId}`);
  }

  const params = new URLSearchParams({
    error: result.error ?? "Unable to cancel the operation right now.",
  });
  redirect(`/operations/${operationId}?${params.toString()}`);
}
