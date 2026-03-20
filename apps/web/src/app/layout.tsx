import type { Metadata } from "next";
import React, { ReactNode } from "react";

import { getServerSession } from "@/server/auth/session";
import { Providers } from "./providers";
import "@/styles/globals.css";

export const metadata: Metadata = {
  title: "zeroFish",
  description: "Event-driven multi-group behavior prediction engine",
};

type RootLayoutProps = {
  children: ReactNode;
};

export default async function RootLayout({ children }: RootLayoutProps) {
  const session = await getServerSession();
  const initialSession = session
    ? {
        userId: session.userId,
        workspaceId: session.workspaceId,
        roles: session.roles,
        attributes: session.attributes,
      }
    : null;

  return (
    <html lang="en">
      <body>
        <Providers initialSession={initialSession}>{children}</Providers>
      </body>
    </html>
  );
}
