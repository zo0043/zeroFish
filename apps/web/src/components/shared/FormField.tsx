import React, { cloneElement, useId } from "react";

type FormControlProps = {
  id?: string;
  "aria-describedby"?: string;
  "aria-invalid"?: boolean | "true" | "false";
};

export type FormFieldProps = {
  label: string;
  id?: string;
  hint?: string;
  error?: string | null;
  errorRole?: "alert" | "status" | null;
  describedBy?: string;
  invalid?: boolean;
  className?: string;
  children: React.ReactElement<FormControlProps>;
};

export function FormField({
  label,
  id,
  hint,
  error,
  errorRole = "alert",
  describedBy,
  invalid = false,
  className,
  children,
}: FormFieldProps) {
  const generatedId = useId();
  const fieldId = id ?? children.props.id ?? generatedId;
  const hintId = hint ? `${fieldId}-hint` : undefined;
  const errorId = error ? `${fieldId}-error` : undefined;

  const combinedDescribedBy =
    [children.props["aria-describedby"], hintId, errorId, describedBy]
      .filter(Boolean)
      .join(" ") || undefined;

  const isInvalid = Boolean(error) || invalid;
  const ariaInvalid = isInvalid ? "true" : children.props["aria-invalid"];

  const control = cloneElement(children, {
    id: fieldId,
    "aria-describedby": combinedDescribedBy,
    "aria-invalid": ariaInvalid,
  });

  return (
    <div className={className ? `event-create__field ${className}` : "event-create__field"}>
      <label className="form-field__label" htmlFor={fieldId}>
        {label}
      </label>
      {hint ? (
        <p className="form-field__hint" id={hintId}>
          {hint}
        </p>
      ) : null}
      {control}
      {error ? (
        <p className="form-field__error" id={errorId} role={errorRole ?? undefined}>
          {error}
        </p>
      ) : null}
    </div>
  );
}
