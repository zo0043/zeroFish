import React, { type ReactNode } from "react";

export type StatusBannerVariant = "error" | "status";

export type StatusBannerProps = {
  variant: StatusBannerVariant;
  children: ReactNode;
  className?: string;
};

export function StatusBanner({ variant, children, className }: StatusBannerProps) {
  const role = variant === "error" ? "alert" : "status";
  const ariaLive = variant === "error" ? "assertive" : "polite";
  const combinedClassName = className ? `event-home__alert ${className}` : "event-home__alert";

  return (
    <p className={combinedClassName} role={role} aria-live={ariaLive} aria-atomic="true">
      {children}
    </p>
  );
}
