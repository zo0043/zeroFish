import type { Metadata } from "next";

import { ACCESS_DENIED_TITLE } from "@/lib/page-title";

import UnauthorizedView from "../unauthorized";

export const metadata: Metadata = {
  title: ACCESS_DENIED_TITLE,
};

export default function UnauthorizedPage() {
  return <UnauthorizedView />;
}
