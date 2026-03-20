import { describe, expect, it } from "vitest";
import { NextRequest } from "next/server";

import { middleware } from "./middleware";

describe("middleware", () => {
  it("redirects protected routes without a session cookie", () => {
    const response = middleware(new NextRequest("http://localhost:3000/events/evt-1"));

    expect(response.headers.get("location")).toBe("http://localhost:3000/unauthorized");
  });

  it("allows protected routes when a session cookie exists", () => {
    const response = middleware(
      new NextRequest("http://localhost:3000/events/evt-1", {
        headers: {
          cookie: "session=jwt-token",
        },
      }),
    );

    expect(response.headers.get("location")).toBeNull();
  });

  it("ignores public routes", () => {
    const response = middleware(new NextRequest("http://localhost:3000/"));

    expect(response.headers.get("location")).toBeNull();
  });
});
