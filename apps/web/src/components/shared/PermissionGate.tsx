"use client";

import React, { ReactNode } from "react";

import { useServerSession } from "@/app/providers";
import type { ServerSession } from "@/server/auth/__init__";
import { hasPermission, type WebPermission } from "@/server/auth/permissions";

type PermissionGateProps = {
  permission: WebPermission;
  children: ReactNode;
  fallback?: ReactNode;
  session?: ServerSession | null;
};

export function PermissionGate({ permission, children, fallback = null, session }: PermissionGateProps) {
  const contextSession = useServerSession();
  const currentSession = session ?? contextSession;

  if (!currentSession || !hasPermission(currentSession, permission)) {
    return <>{fallback}</>;
  }

  return <>{children}</>;
}
