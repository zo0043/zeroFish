import { NextResponse, type NextRequest } from "next/server";

import { routes } from "@/lib/routes";
import { parseBearerTokenSession, parseServerSession } from "@/server/auth/__init__";

const PROTECTED_PREFIXES = ["/events", "/audit", "/operations"];

export function middleware(request: NextRequest): NextResponse {
  if (!isProtectedPath(request.nextUrl.pathname)) {
    return NextResponse.next();
  }

  const authorization = request.headers.get("authorization");
  if (authorization?.toLowerCase().startsWith("bearer ")) {
    const token = authorization.slice("bearer ".length).trim();
    if (parseBearerTokenSession(token)) {
      return NextResponse.next();
    }
  }

  const sessionPayload = request.cookies.get("zf_session")?.value;
  const sessionSignature = request.cookies.get("zf_session_sig")?.value;
  if (parseServerSession(sessionPayload, sessionSignature)) {
    return NextResponse.next();
  }

  return NextResponse.redirect(new URL(routes.unauthorized(), request.url));
}

export const config = {
  matcher: ["/events/:path*", "/audit/:path*", "/operations/:path*"],
};

function isProtectedPath(pathname: string): boolean {
  return PROTECTED_PREFIXES.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`));
}
