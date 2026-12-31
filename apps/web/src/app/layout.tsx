import type { Metadata } from "next";
import { ReactNode } from "react";

import { resolveServerSession } from "@/server/auth/__init__";

import { Providers } from "./providers";
import "@/styles/globals.css";

export const metadata: Metadata = {
  title: {
    default: "zeroFish",
    template: "%s | zeroFish",
  },
  description: "Event-driven multi-group behavior prediction engine",
};

type RootLayoutProps = {
  children: ReactNode;
};

export default async function RootLayout({ children }: RootLayoutProps) {
  const session = await resolveServerSession();

  return (
    <html lang="en">
      <body>
        <Providers session={session}>{children}</Providers>
      </body>
    </html>
  );
}
