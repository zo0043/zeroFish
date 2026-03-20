"use client";

import { QueryClientProvider } from "@tanstack/react-query";
import React, { createContext, ReactNode, useContext, useState } from "react";

import { useEventStream } from "@/hooks/use-event-stream";
import { useOperationStream } from "@/hooks/use-operation-stream";
import { createQueryClient } from "@/lib/query-client";
import type { ServerSession } from "@/server/auth/session";

export type AppShellSession = Omit<ServerSession, "token">;

const SessionContext = createContext<AppShellSession | null>(null);

type ProvidersProps = {
  children: ReactNode;
  initialSession?: AppShellSession | null;
};

function StreamBindings() {
  useEventStream();
  useOperationStream();

  return null;
}

export function Providers({ children, initialSession = null }: ProvidersProps) {
  const [queryClient] = useState(() => createQueryClient());

  return (
    <SessionContext.Provider value={initialSession}>
      <QueryClientProvider client={queryClient}>
        <StreamBindings />
        {children}
      </QueryClientProvider>
    </SessionContext.Provider>
  );
}

export function useSession() {
  return useContext(SessionContext);
}
