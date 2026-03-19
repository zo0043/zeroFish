"use server";

import { redirect } from "next/navigation";

import { createEvent } from "@/server/dal/create-event";

export async function submitCreateEvent(formData: FormData) {
  const title = String(formData.get("title") ?? "").trim();
  const kind = String(formData.get("kind") ?? "policy").trim();
  const manualHypothesis = String(formData.get("manualHypothesis") ?? "").trim();

  const result = await createEvent({
    title,
    kind,
    manualHypothesis: manualHypothesis || undefined,
  });

  if (result.operationId) {
    redirect(`/operations/${result.operationId}`);
  }

  const params = new URLSearchParams({
    error: result.error ?? "Unable to create the event right now.",
  });
  redirect(`/events/new?${params.toString()}`);
}
