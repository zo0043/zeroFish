import { NextRequest, NextResponse } from "next/server";

import { routes } from "@/lib/routes";
import { getSessionCookieName } from "@/server/auth/session";

function isProtectedPath(pathname: string) {
  return pathname === "/events" || pathname.startsWith("/events/") || pathname === "/operations" || pathname.startsWith("/operations/");
}

export function middleware(request: NextRequest) {
  if (!isProtectedPath(request.nextUrl.pathname)) {
    return NextResponse.next();
  }

  if (!request.cookies.get(getSessionCookieName())?.value) {
    return NextResponse.redirect(new URL(routes.unauthorized(), request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/events/:path*", "/operations/:path*"],
};
