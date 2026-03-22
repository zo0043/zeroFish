"use client";

import { QueryClientProvider } from "@tanstack/react-query";
import React, { createContext, ReactNode, useContext, useMemo, useState } from "react";

import { useEventStream } from "@/hooks/use-event-stream";
import { useOperationStream } from "@/hooks/use-operation-stream";
import { createQueryClient } from "@/lib/query-client";
import type { ServerSession } from "@/server/auth/__init__";

const ServerSessionContext = createContext<ServerSession | null>(null);

type ProvidersProps = {
  children: ReactNode;
  session?: ServerSession | null;
};

export function Providers({ children, session = null }: ProvidersProps) {
  const [queryClient] = useState(() => createQueryClient());

  return (
    <ServerSessionContext.Provider value={session}>
      <QueryClientProvider client={queryClient}>
        <StreamSubscriptions session={session} />
        {children}
      </QueryClientProvider>
    </ServerSessionContext.Provider>
  );
}

export function useServerSession() {
  return useContext(ServerSessionContext);
}

function StreamSubscriptions({ session }: { session: ServerSession | null }) {
  const pathname = typeof window === "undefined" ? null : window.location.pathname;
  const targets = useMemo(() => resolveStreamTargets(pathname), [pathname]);

  useEventStream({
    enabled: Boolean(session && targets.eventId),
    eventId: targets.eventId,
    session,
  });
  useOperationStream({
    enabled: Boolean(session && targets.operationId),
    operationId: targets.operationId,
    session,
  });

  return null;
}

function resolveStreamTargets(pathname: string | null) {
  if (!pathname) {
    return {
      eventId: null,
      operationId: null,
    };
  }

  const eventMatch = pathname.match(/^\/events\/([^/]+?)(?:\/(audit|workbench|compare))?\/?$/);
  if (eventMatch && eventMatch[1] !== "new") {
    return {
      eventId: decodeURIComponent(eventMatch[1]),
      operationId: null,
    };
  }

  const operationMatch = pathname.match(/^\/operations\/([^/]+?)\/?$/);
  if (operationMatch) {
    return {
      eventId: null,
      operationId: decodeURIComponent(operationMatch[1]),
    };
  }

  return {
    eventId: null,
    operationId: null,
  };
}
