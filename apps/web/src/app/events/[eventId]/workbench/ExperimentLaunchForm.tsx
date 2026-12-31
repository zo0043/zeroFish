"use client";

import React, { useActionState, useEffect, useRef, useState } from "react";

import { FormField } from "@/components/shared/FormField";
import type { LaunchExperimentActionState } from "./actions";

type ExperimentLaunchFormProps = {
  action: (
    prevState: LaunchExperimentActionState,
    formData: FormData,
  ) => Promise<LaunchExperimentActionState>;
  defaultBranchProbability: number | null;
};

export default function ExperimentLaunchForm({
  action,
  defaultBranchProbability,
}: ExperimentLaunchFormProps) {
  const initialProbability = defaultBranchProbability === null ? "" : String(defaultBranchProbability);
  const initialState: LaunchExperimentActionState = {
    values: {
      name: "",
      branchProbability: initialProbability,
    },
    fieldErrors: {},
    formError: null,
  };

  const [state, formAction, isPending] = useActionState(action, initialState);
  const [name, setName] = useState(initialState.values.name);
  const [branchProbability, setBranchProbability] = useState(initialState.values.branchProbability);

  const nameRef = useRef<HTMLInputElement>(null);
  const probabilityRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (state.fieldErrors.name) {
      nameRef.current?.focus();
    } else if (state.fieldErrors.branchProbability) {
      probabilityRef.current?.focus();
    }
  }, [state]);

  const formErrorId = state.formError ? "experiment-launch-form-error" : undefined;

  return (
    <form action={formAction} aria-describedby={formErrorId} className="event-create__form">
      {state.formError ? (
        <p className="event-home__alert" id={formErrorId} role="alert">
          {state.formError}
        </p>
      ) : null}

      <FormField
        error={state.fieldErrors.name}
        errorRole="alert"
        hint="Required. Enter a descriptive name for this experiment."
        label="Name"
      >
        <input
          name="name"
          onChange={(event) => setName(event.currentTarget.value)}
          placeholder="Dollar squeeze what-if"
          ref={nameRef}
          required
          type="text"
          value={name}
        />
      </FormField>

      <FormField
        error={state.fieldErrors.branchProbability}
        errorRole={state.fieldErrors.name ? null : "alert"}
        hint="Optional. Enter a decimal between 0 and 1 in steps of 0.01."
        label="Primary branch probability"
      >
        <input
          max="1"
          min="0"
          name="branchProbability"
          onChange={(event) => setBranchProbability(event.currentTarget.value)}
          ref={probabilityRef}
          step="0.01"
          type="number"
          value={branchProbability}
        />
      </FormField>

      <button className="primary-button" disabled={isPending} type="submit">
        Run experiment
      </button>
    </form>
  );
}
